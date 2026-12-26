.PHONY: update test

# Write the ebuilds of the latest releases.
update:
	python3 -B scripts/update.py

test:
	python3 -B -m unittest discover -s scripts -p '*_test.py'
