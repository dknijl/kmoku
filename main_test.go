package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func request(handler http.Handler, path string) *httptest.ResponseRecorder {
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, httptest.NewRequest("GET", "http://localhost"+path, nil))
	return rec
}

func TestListenHost(t *testing.T) {
	for _, tc := range []struct {
		listen, host string
		status       int
	}{
		{"192.168.0.200", "192.168.0.200:8765", 404},
		{"192.168.0.200", "localhost", 403},
		{"192.168.0.200", "other.example:8765", 403},
		{"127.0.0.1", "192.168.0.200:8765", 403},
		{"127.0.0.1", "localhost:8765", 404},
	} {
		req := httptest.NewRequest("GET", "http://"+tc.host+"/api/unknown", nil)
		rec := httptest.NewRecorder()
		api{}.routes(tc.listen).ServeHTTP(rec, req)
		if rec.Code != tc.status {
			t.Errorf("listen %s, host %s: got %d, want %d", tc.listen, tc.host, rec.Code, tc.status)
		}
	}
}

func TestInvalidRequest(t *testing.T) {
	handler := api{}.routes("127.0.0.1")
	for _, path := range []string{
		"/api/search", "/api/search?q=%20", "/api/search?q=%00", "/api/search?q=%FF", "/api/search?q=" + strings.Repeat("本", 101),
		"/api/search?scope=other&q=abc", "/api/search?scope=catalog&volume=10", "/api/search?scope=catalog&limit=101",
		"/api/search?q=x&page=0", "/api/search?q=x&limit=-1", "/api/volumes/a/pages/1", "/api/volumes/1/pages/0", "/api/volumes/10/pdf",
	} {
		rec := request(handler, path)
		if rec.Code != 400 || !json.Valid(rec.Body.Bytes()) {
			t.Errorf("%s: %d %s", path, rec.Code, rec.Body)
		}
	}
}

func TestPDFRange(t *testing.T) {
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "kokusho1.pdf"), []byte("%PDF-1.7"), 0600); err != nil {
		t.Fatal(err)
	}
	handler := api{pdfDir: dir}.routes("127.0.0.1")
	req := httptest.NewRequest("GET", "http://127.0.0.1:8765/api/volumes/1/pdf", nil)
	req.Header.Set("Range", "bytes=0-3")
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)
	if rec.Code != 206 || rec.Body.String() != "%PDF" {
		t.Fatalf("range: %d %s", rec.Code, rec.Body)
	}
	if rec := request(handler, "/api/volumes/2/pdf"); rec.Code != 404 {
		t.Fatal(rec.Code)
	}
}

func TestKokushoDB(t *testing.T) {
	if os.Getenv("KOKUSHO_INTEGRATION") != "1" {
		t.Skip("set KOKUSHO_INTEGRATION=1 for the local catalog")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	db, err := connect(ctx)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	var readOnly string
	if err = db.QueryRow(ctx, "show transaction_read_only").Scan(&readOnly); err != nil || readOnly != "on" {
		t.Fatal("read only", readOnly, err)
	}
	handler := api{db: db}.routes("127.0.0.1")
	get := func(path string, dest any) {
		t.Helper()
		rec := request(handler, path)
		if rec.Code != 200 {
			t.Fatalf("%s: %d %s", path, rec.Code, rec.Body)
		}
		if err := json.Unmarshal(rec.Body.Bytes(), dest); err != nil {
			t.Fatal(err)
		}
	}
	var volumes []struct{ Pages int }
	get("/api/volumes", &volumes)
	total := 0
	for _, v := range volumes {
		total += v.Pages
	}
	if len(volumes) != 9 || total != 7796 {
		t.Fatal(volumes)
	}
	type item struct {
		Title, Excerpt string
		Volume, Page   int
	}
	for _, test := range []struct{ scope, q, want string }{
		{"full", "源氏　物語", "源氏物語"}, {"ocr", "源氏物語", "源氏物語"},
		{"title", "天柱考証", "天之真柱考証"}, {"author", "鶴峯戊申", "天之真柱考証"},
		{"reading", "あねがこうじかなづかい", "姉小路仮名つかひ"}, {"catalog", "姉小路", "姉小路"},
	} {
		var result struct {
			Total int
			Items []item
		}
		get("/api/search?volume=1&scope="+test.scope+"&q="+url.QueryEscape(test.q), &result)
		found := false
		for _, row := range result.Items {
			if row.Volume != 1 {
				t.Fatalf("wrong volume %d", row.Volume)
			}
			found = found || strings.Contains(row.Title+row.Excerpt, test.want)
		}
		if result.Total < 1 || !found {
			t.Errorf("%s: missing %s", test.scope, test.want)
		}
	}
	var page struct {
		Page    int
		Entries []item
		OCR     []struct {
			LineID int
			Box    [4]float64
		}
	}
	get("/api/volumes/1/pages/100", &page)
	if page.Page != 100 || len(page.OCR) == 0 || len(page.Entries) == 0 || page.Entries[0].Title != "姉小路仮名つかひ" {
		t.Fatal("page 100")
	}
	for _, line := range page.OCR {
		b := line.Box
		if line.LineID <= 0 || b[0] < 0 || b[1] < 0 || b[2] > 1 || b[3] > 1 || b[0] >= b[2] || b[1] >= b[3] {
			t.Fatalf("invalid OCR line coordinates: %+v", line)
		}
	}
	if r := request(handler, "/api/volumes/1/pages/750"); r.Code != 404 {
		t.Fatal(r.Code)
	}
	var empty struct {
		Total int
		Items []item
	}
	get("/api/search?q=源氏物語&page=99999&limit=1", &empty)
	if empty.Total != 274 || empty.Items == nil || len(empty.Items) != 0 {
		t.Fatal(empty)
	}
}
