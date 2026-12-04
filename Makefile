.PHONY: data backtest experiments report dashboard api demo demo-stop test clean

# The API listens on 8200 and the UI on 4200. Override both together, e.g. make demo API_PORT=8210 UI_PORT=4210
API_PORT ?= 8200
UI_PORT ?= 4200

data:
	python3 -m kindling.simulate

backtest: data
	python3 -m kindling.backtest pql
	python3 -m kindling.backtest health
	python3 -m kindling.backtest lr

# Separate runs, each reported in its own results file (they never change the headline numbers)
experiments: data
	python3 -m kindling.simulate --calendars district
	python3 -m kindling.simulate --admin-noise 0.25
	python3 -m kindling.backtest districts
	python3 -m kindling.backtest pql_admin
	python3 -m kindling.backtest sweep

report: backtest
	python3 -m kindling.report

dashboard:
	streamlit run dashboard/app.py

api:
	uvicorn kindling.api:app --reload --port $(API_PORT)

# One command for the demo: builds the data if missing, saves the Pipeline snapshots, builds the UI,
# starts the API and the UI with the webhooks blanked, and prints the URL. Ctrl-C stops both.
demo:
	@API_PORT=$(API_PORT) UI_PORT=$(UI_PORT) bash scripts/demo.sh

# The reset: frees the two ports (kills only what is listening on them).
demo-stop:
	@API_PORT=$(API_PORT) UI_PORT=$(UI_PORT) bash scripts/demo.sh stop

test:
	pytest -q

clean:
	rm -f data/*.duckdb
	rm -f results/*.md results/*.html results/*.png
