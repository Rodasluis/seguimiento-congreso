# Envoltura para Linux y la CI. En Windows: uv run python -m pipeline <comando>
PY = uv run python -m pipeline

.PHONY: all descargar silver gold pdf votaciones historico excel bases empaquetar restaurar test site
all:
	$(PY) all
descargar:
	$(PY) descargar
silver:
	$(PY) silver
gold:
	$(PY) gold
pdf:
	$(PY) pdf
votaciones:
	$(PY) votaciones
historico:
	$(PY) historico
excel:
	$(PY) excel
bases:
	$(PY) bases
empaquetar:
	$(PY) empaquetar
restaurar:
	$(PY) restaurar
test:
	$(PY) test
site:
	cd site && npm ci && npm run build
