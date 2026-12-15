test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara926 demo

serve:
	./bin/ara926 serve

grafico:
	./bin/ara926 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara926 grafico /tmp/grafico-926.svg
	diff assets/grafico.svg /tmp/grafico-926.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
