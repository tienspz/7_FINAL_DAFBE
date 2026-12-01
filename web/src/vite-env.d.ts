/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Absolute backend origin, for example https://aicor-api.example.com. */
  readonly VITE_AICOR_API_BASE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
