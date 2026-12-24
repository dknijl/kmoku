package main

import (
	"net/http"
	"strings"
	"unicode/utf8"

	"golang.org/x/text/unicode/norm"
)

const entryFields = `
 e.id AS "entryId", e.heading_raw AS title, e.raw_entry_text AS excerpt,
 (select string_agg(r.expanded_reading,'・' order by r.ordinal) from kokusho.entry_reading r where r.entry_id=e.id) as reading,
 (select string_agg(c.name_raw,'・' order by c.ordinal) from kokusho.entry_contributor c where c.entry_id=e.id) as author`

func (a api) page(w http.ResponseWriter, r *http.Request) {
	v, ok := positive(r.PathValue("volume"))
	page, valid := positive(r.PathValue("page"))
	if !ok || v > 9 || !valid {
		problem(w, 400, "巻またはページの指定が不正です。")
		return
	}
	a.query(w, r, `
 select json_build_object('volume',p.volume,'page',p.pdf_page,'label',p.printed_page_label,
 'text',coalesce(p.embedded_search,''),
 'ocr',coalesce((select json_agg(json_build_object(
   'lineId',line_id,'band',band,'text',raw_text,
   'box',json_build_array(x0::real/raster_width,y0::real/raster_height,x1::real/raster_width,y1::real/raster_height)
 ) order by band,ordinal)
 from kokusho.ocr_search where page_id=p.id),'[]'),
 'entries',coalesce((select json_agg(x) from (select `+entryFields+`
 from kokusho.image_checked_active_entries e where e.first_page_id=p.id order by e.printed_ordinal,e.id) x),'[]'))
 from kokusho.source_page p where p.volume=$1 and p.pdf_page=$2`, v, page)
}

// The scope selects a fixed SQL fragment. All request data is bound separately.
const fullText = `
 select p.volume,p.pdf_page as page,p.printed_page_label as label,p.id as id
 from kokusho.source_page p
 where p.embedded_search &@ $1 and ($2::int=0 or p.volume=$2)`

const ocr = `
 select volume,pdf_page as page, printed_page_label as label,line_id as id,band,ordinal
 from kokusho.ocr_search where search_text &@ $1 and ($2::int=0 or volume=$2)`

const catalog = `
 select p.volume,p.pdf_page as page,p.printed_page_label as label,e.id,e.printed_ordinal
 from kokusho.image_checked_active_entries e join kokusho.source_page p on p.id=e.first_page_id
 where ($2::int=0 or p.volume=$2) and ($1::text='' or (`

const titleMatch = `e.heading_search &@ $1 or exists(select from kokusho.entry_title t where t.entry_id=e.id and t.text_search &@ $1)`
const authorMatch = `exists(select from kokusho.entry_contributor c where c.entry_id=e.id and c.name_search &@ $1)`
const readingMatch = `exists(select from kokusho.entry_reading r where r.entry_id=e.id and r.expanded_reading &@ $1)`

var catalogFilters = map[string]string{
	"catalog": titleMatch + " or " + authorMatch + " or " + readingMatch,
	"title":   titleMatch,
	"author":  authorMatch,
	"reading": readingMatch,
}

func searchSQL(scope string) string {
	var matches, fields, join, order string
	switch scope {
	case "full":
		matches = fullText
		fields = `substring(p.embedded_search from greatest(strpos(p.embedded_search,$1)-40,1) for 100+length($1)) as excerpt`
		join = "join kokusho.source_page p on p.id=m.id"
	case "ocr":
		matches = ocr
		fields = `m.id as "lineId",m.band,l.raw_text as excerpt`
		join = "join kokusho.ocr_line l on l.id=m.id"
		order = "band,ordinal,"
	default:
		filter, ok := catalogFilters[scope]
		if !ok {
			return ""
		}
		matches = catalog + filter + "))"
		fields = entryFields
		join = "join kokusho.catalog_entry e on e.id=m.id"
		order = "printed_ordinal,"
	}
	// Count only matching keys. Fetch large text fields for the requested slice.
	return `with matches as materialized (` + matches + `),
 slice as (select *,row_number() over(order by volume,page,` + order + `id) as pos
 from matches order by pos limit $3 offset $4)
 select json_build_object('total',(select count(*) from matches),
 'items',coalesce((select json_agg(x order by m.pos) from slice m ` + join + `
 cross join lateral (select m.volume,m.page,m.label,` + fields + `) x),'[]'))`
}

func (a api) search(w http.ResponseWriter, r *http.Request) {
	params := r.URL.Query()
	scope := params.Get("scope")
	if scope == "" {
		scope = "full"
	}
	sql := searchSQL(scope)
	q := strings.Join(strings.Fields(norm.NFKC.String(params.Get("q"))), "")
	if sql == "" || !utf8.ValidString(q) || strings.ContainsRune(q, 0) || utf8.RuneCountInString(q) > 100 || (q == "" && scope != "catalog") {
		problem(w, 400, "検索対象とキーワード（1〜100文字）を確認してください。")
		return
	}
	volume, page, limit := 0, 1, 20
	for _, param := range []struct {
		name string
		dest *int
		max  int
	}{{"volume", &volume, 9}, {"page", &page, 1000000}, {"limit", &limit, 100}} {
		if params.Has(param.name) {
			n, ok := positive(params.Get(param.name))
			if !ok || n > param.max {
				problem(w, 400, "巻・ページ・件数の指定を確認してください。")
				return
			}
			*param.dest = n
		}
	}
	a.query(w, r, sql, q, volume, limit, (page-1)*limit)
}
