PROJECT := yomotsu-yadori
ROM := build/$(PROJECT).gb
OBJECTS := obj/main.o obj/input.o
RGBASM ?= rgbasm
RGBLINK ?= rgblink
RGBFIX ?= rgbfix
PYTHON ?= python3
NODE ?= node

.DEFAULT_GOAL := all
.DELETE_ON_ERROR:
.PHONY: all web test

all: $(ROM)

obj/%.o: src/%.asm include/hardware.inc include/input.inc
	mkdir -p obj
	$(RGBASM) -I include/ -I obj/ -o $@ $<

$(ROM): $(OBJECTS) Makefile
	mkdir -p build
	$(RGBLINK) -m obj/$(PROJECT).map -n obj/$(PROJECT).sym -o $@ $(OBJECTS)
	$(RGBFIX) -v -p 0xFF -t YOMOTSUYADORI -m 0x1B -r 0x02 $@

web: $(ROM)
	mkdir -p build/web/rom
	cp -R web/. build/web/
	rm -f build/web/hub-bgm.wav build/web/heartbeat.js build/web/heartbeat-samples.js build/web/capture-sample.js build/web/heartbeat-check.html build/web/heartbeat-check.js build/web/heartbeat-heavy.js
	cp $(ROM) build/web/rom/$(PROJECT).gb

test: web
	$(NODE) --check web/vendor/binjgb-simple.js
	$(NODE) tests/smoke.cjs
	$(NODE) tests/runtime_routes.cjs
	$(NODE) tests/route_timing.cjs
	$(NODE) tests/exchanges.cjs
	$(NODE) tests/optional_closets.cjs
	$(NODE) tests/diary.cjs
	$(NODE) tests/hub_music.cjs
	$(PYTHON) tests/test_convert_bg.py
	$(PYTHON) tests/test_prototype_views.py
	$(PYTHON) tests/runtime_data.py

obj/main.o: obj/prototype.inc obj/heartbeat.inc include/floor-map.inc include/text-bank.inc include/runtime-render.inc include/runtime-route.inc include/hub-music.inc include/movement-sound.inc obj/hub_music_data.inc

obj/hub_music_data.inc: tools/generate_hub_music.py
	$(PYTHON) tools/generate_hub_music.py asm $@

obj/heartbeat.inc: tools/generate_heartbeat.py assets/heartbeat-recording.json assets/heartbeat-phase.json
	$(PYTHON) tools/generate_heartbeat.py $@

obj/prototype.inc: tools/generate_prototype.py tools/photo_art.py tools/runtime_projection.py tools/boundary_trim.py tools/stages.py tools/puzzles.py assets/prototype_glyphs.py $(wildcard assets/views/*.png)
	$(PYTHON) tools/generate_prototype.py $@
