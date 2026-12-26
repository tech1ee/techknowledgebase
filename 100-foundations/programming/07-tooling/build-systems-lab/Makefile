.PHONY: all clean

all: build/message.txt

build:
	mkdir -p $@

build/message.txt: src/message.txt | build
	cp $< $@

clean:
	rm -rf build
