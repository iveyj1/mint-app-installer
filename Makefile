SCRIPTS = install-mint-apps installmintdeps install-debian-nerd-fonts install-brave-flatpak reset-cinnamon-settings

all:
	@echo 'Provisioning is explicit: review README.md and run the desired script. Use make check for tests only.'

check:
	@for script in $(SCRIPTS); do bash -n "$$script" || exit; done
	python3 tests/scripts.py

.PHONY: all check
