# Obraz stacji wizyjnej na sortowni (edge/sortownia/README.md). Budowa z katalogu głównego repozytorium, na komputerze
# z internetem i z artefaktami modelu (versions/v4_onnx/artefakty/model_fp32.onnx, poza gitem):
#   docker build -f edge/sortownia/Dockerfile -t glazurex/sortownia:$(git rev-parse --short HEAD) .
# Kontekst budowy ogranicza Dockerfile.dockerignore obok (tylko pliki, których serwis potrzebuje, bez data/).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/api:/app \
    GLAZUREX_SORTOWNIA_DANE=/dane \
    GLAZUREX_SORTOWNIA_PORT=8104 \
    GLAZUREX_WATKI=4 \
    TZ=Europe/Warsaw

WORKDIR /app
COPY edge/sortownia/requirements.txt edge/sortownia/requirements.txt
RUN pip install --no-cache-dir -r edge/sortownia/requirements.txt

# Kod modelu (kontrakt, normalizacja kartą szarości, wersja v4_onnx) i plik ONNX ze sprawdzaną sumą SHA-256
COPY api/api/__init__.py api/api/
COPY api/api/ai/__init__.py api/api/ai/
COPY api/api/ai/wady_model/__init__.py api/api/ai/wady_model/base.py api/api/ai/wady_model/kolor.py api/api/ai/wady_model/
COPY api/api/ai/wady_model/versions/__init__.py api/api/ai/wady_model/versions/
COPY api/api/ai/wady_model/versions/v4_onnx/__init__.py api/api/ai/wady_model/versions/v4_onnx/model.py \
     api/api/ai/wady_model/versions/v4_onnx/artefakty.json api/api/ai/wady_model/versions/v4_onnx/
COPY api/api/ai/wady_model/versions/v4_onnx/artefakty/model_fp32.onnx api/api/ai/wady_model/versions/v4_onnx/artefakty/
# Próg P(ok) do kontrolera (właściciel: Grzegorz Lis); zmiana progu = nowy obraz albo plik podpięty z zewnątrz
COPY api/api/contexts_boundaries/jakosc_bc/zalozenia.yaml api/api/contexts_boundaries/jakosc_bc/
# Serwis
COPY edge/__init__.py edge/
COPY edge/sortownia/__init__.py edge/sortownia/__main__.py edge/sortownia/aplikacja.py edge/sortownia/inspekcja.py \
     edge/sortownia/magazyn.py edge/sortownia/pomiar.py edge/sortownia/ustawienia.py edge/sortownia/

RUN useradd --system --uid 10001 stacja && mkdir -p /dane && chown stacja /dane
USER stacja
VOLUME ["/dane"]
EXPOSE 8104
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8104/health', timeout=2)"
CMD ["python", "-m", "edge.sortownia"]
