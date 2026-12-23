GO := go
ifneq ($(wildcard .tools/go/bin/go),)
# macOS make 3.81 may resolve commands using the PATH it inherited.
GO := ./.tools/go/bin/go
export GOPATH := $(CURDIR)/.tools/gopath
export GOCACHE := $(CURDIR)/.tools/build
endif

.PHONY: build run run-lan test integration links
build:
	$(GO) build -o kokusho .
	npm --prefix web run build

run: build
	./kokusho

run-lan: build
	KOKUSHO_HOST=192.168.0.200 ./kokusho

test:
	$(GO) vet ./...
	$(GO) test ./...
	npm --prefix web run check

integration:
	KOKUSHO_INTEGRATION=1 $(GO) test -count=1 -v ./...

# Import generated link data only. Building the app never runs OCR.
LINK_DATA ?= ../kokusho/data
links:
	test -s "$(LINK_DATA)/work-links.json"
	test -s "$(LINK_DATA)/nijl/index.json"
	cp "$(LINK_DATA)/work-links.json" web/src/work-links.json
	mkdir -p web/public/assets/nijl
	cp -R "$(LINK_DATA)/nijl/." web/public/assets/nijl/
	npm --prefix web run build
