import type { NextConfig } from "next";

// Panel nie ma własnych danych: wszystko bierze z API Glazurex (api/api/main.py, `poetry run pypyr start_api`).
// Adres API: zmienna GLAZUREX_API_URL, domyślnie http://127.0.0.1:8101 (ten sam komputer albo devcontainer).
const config: NextConfig = {
  poweredByHeader: false,
};

export default config;
