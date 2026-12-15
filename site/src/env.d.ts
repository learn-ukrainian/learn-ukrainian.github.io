/// <reference types="astro/client" />

declare module '*.astro' {
  const Component: unknown;
  export default Component;
}

declare namespace NodeJS {
  interface ProcessEnv {
    readonly LU_TRAIL_POST?: string;
  }
}
