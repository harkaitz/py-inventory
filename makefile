.POSIX: # POSIX Makefile, use make,gmake,pdpmake,bmake
.SUFFIXES:
.PHONY: all clean install check

PROJECT    =inventory
VERSION    =1.0.0
PYTHON3    =python3
PREFIX     =/usr/local
TOOLCHAINS =noarch
EXE        =$(HOMEDRIVE:C:=.exe)
DESTDIR    =$(HOMEDRIVE)

all:
clean:
install:
check:
## -- BLOCK:python --
help:
	@echo 'install      : Install using pip.'
	@echo 'uninstall    : Remove using pip.'
	@echo 'clean        : Remove generated egg-info files.'
	@echo ''
install:
	test -n "$(DESTDIR)" || $(PYTHON3) -m pip install --break-system-packages -e .
uninstall:
	test -n "$(DESTDIR)" || $(PYTHON3) -m pip uninstall $(PROJECT)
clean:
	rm -rf $(PROJECT).egg-info
## -- BLOCK:python --
