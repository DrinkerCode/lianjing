import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Tauri 通过固定端口读 dev server；预览包用相对路径，便于单文件分发
export default defineConfig({
  plugins: [react()],
  base: "./",
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    host: "127.0.0.1",
  },
  build: {
    target: "chrome105",
    minify: "esbuild",
    sourcemap: false,
    assetsInlineLimit: 4096,
    cssCodeSplit: false,
    rollupOptions: {
      // 两套入口：index.html 是 React 工作台，pet.html 是一二布布的 Canvas 桌宠
      input: {
        main: "index.html",
        pet: "pet.html",
      },
    },
  },
});
