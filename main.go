package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"net"
	"net/http"
	"net/netip"
	"os"
	"path/filepath"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

type api struct {
	db     *pgxpool.Pool
	pdfDir string
}

func env(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}

func connect(ctx context.Context) (*pgxpool.Pool, error) {
	config, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
	if err != nil {
		return nil, err
	}
	c := config.ConnConfig
	if os.Getenv("DATABASE_URL") == "" {
		c.Host = env("PGHOST", "/Users/dkc/temp/dot/kokusho-ocr/pgsock")
		if os.Getenv("PGPORT") == "" {
			c.Port = 56432
		}
		c.Database = env("PGDATABASE", "kokusho")
		c.User = env("PGUSER", "dkc")
	}
	c.RuntimeParams["default_transaction_read_only"] = "on"
	c.RuntimeParams["statement_timeout"] = "8000"
	config.MaxConns = 8
	db, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		return nil, err
	}
	if err = db.Ping(ctx); err != nil {
		db.Close()
		return nil, err
	}
	return db, nil
}

func main() {
	host, err := netip.ParseAddr(env("KOKUSHO_HOST", "127.0.0.1"))
	if err != nil || !host.Is4() || !(host.IsLoopback() || host.IsPrivate()) {
		log.Fatal("KOKUSHO_HOST にはループバックまたはプライベートIPv4アドレスを指定してください。")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	db, err := connect(ctx)
	cancel()
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	a := api{db, env("PDF_DIR", "pdf")}
	srv := http.Server{
		Addr:              net.JoinHostPort(host.String(), env("PORT", "8765")),
		Handler:           a.routes(host.String()),
		ReadHeaderTimeout: 5 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	log.Printf("http://%s", srv.Addr)
	log.Fatal(srv.ListenAndServe())
}

func (a api) routes(listenHost string) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/volumes", a.volumes)
	mux.HandleFunc("GET /api/search", a.search)
	mux.HandleFunc("GET /api/volumes/{volume}/pages/{page}", a.page)
	mux.HandleFunc("GET /api/volumes/{volume}/pdf", a.pdf)
	mux.HandleFunc("GET /api/", func(w http.ResponseWriter, r *http.Request) { problem(w, 404, "APIが見つかりません。") })
	mux.Handle("GET /", http.FileServer(http.Dir("web/dist")))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		host, _, err := net.SplitHostPort(r.Host)
		if err != nil {
			host = r.Host
		}
		if host != listenHost && !(listenHost == "127.0.0.1" && host == "localhost") {
			problem(w, 403, "接続先のホスト名を確認してください。")
			return
		}
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cross-Origin-Resource-Policy", "same-origin")
		mux.ServeHTTP(w, r)
	})
}

func send(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(v); err != nil {
		log.Print(err)
	}
}

func problem(w http.ResponseWriter, status int, message string) {
	send(w, status, map[string]string{"error": message})
}

func (a api) query(w http.ResponseWriter, r *http.Request, sql string, args ...any) {
	var data json.RawMessage
	err := a.db.QueryRow(r.Context(), sql, args...).Scan(&data)
	switch {
	case errors.Is(err, pgx.ErrNoRows):
		problem(w, 404, "ページが見つかりません。")
	case err != nil:
		log.Printf("query: %v", err)
		problem(w, 503, "データを取得できませんでした。時間をおいて再試行してください。")
	default:
		send(w, 200, data)
	}
}

func (a api) volumes(w http.ResponseWriter, r *http.Request) {
	a.query(w, r, `select coalesce(json_agg(json_build_object('volume',volume,'kind',kind,'pages',page_count)
 order by volume),'[]') from kokusho.source_volume`)
}

func positive(s string) (int, bool) {
	n, err := strconv.ParseInt(s, 10, 32)
	return int(n), err == nil && n > 0
}

func (a api) pdf(w http.ResponseWriter, r *http.Request) {
	v, ok := positive(r.PathValue("volume"))
	if !ok || v > 9 {
		problem(w, 400, "巻の指定が不正です。")
		return
	}
	// Serve only the nine known files. PDF.js uses byte ranges for individual pages.
	path := filepath.Join(a.pdfDir, fmt.Sprintf("kokusho%d.pdf", v))
	if _, err := os.Stat(path); err != nil {
		problem(w, 404, "原本PDFを開けません。保存先を確認してください。")
		return
	}
	w.Header().Set("Cache-Control", "private, max-age=3600")
	http.ServeFile(w, r, path)
}
