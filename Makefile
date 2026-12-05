.PHONY: test demo

# Run the test suite (stdlib unittest, no dependencies)
test:
	python3 -m unittest discover -s tests -v

# Print the demo candidate ledger (needs python3 only)
demo:
	cd skills/product-research && python3 scripts/ledger.py report --file ../../examples/nc-headphones-ledger.json
