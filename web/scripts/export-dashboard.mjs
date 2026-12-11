import { writeFile } from "node:fs/promises"
import { fileURLToPath } from "node:url"
import { build } from "vite"
import { SAMPLE_LIMIT, TIME_ZONE } from "../src/lib/thingsboard.ts"

const root = fileURLToPath(new URL("..", import.meta.url))
const bundle = await build({
  root,
  configFile: fileURLToPath(new URL("../vite.config.ts", import.meta.url)),
  define: { "process.env.NODE_ENV": JSON.stringify("production") },
  build: {
    lib: { entry: fileURLToPath(new URL("../src/main.tsx", import.meta.url)), formats: ["iife"], name: "SmartRoomMini" },
    write: false,
    cssCodeSplit: false,
    minify: true,
  },
})

const files = (Array.isArray(bundle) ? bundle : [bundle]).flatMap((entry) => entry.output)
const script = files.find((file) => file.type === "chunk" && file.isEntry)?.code
const css = files.find((file) => file.type === "asset" && file.fileName.endsWith(".css"))?.source
if (!script || typeof css !== "string") throw new Error("Dashboard build did not produce inline JavaScript and CSS.")

const application = [
  '<!doctype html><html lang="vi" data-thingsboard="true"><head>',
  '<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">',
  "<title>SmartRoom Mini</title>",
  `<style>${css.replace(/<\/style/gi, "<\\/style")}</style></head>`,
  `<body><div id="root"></div><script>${script.replace(/<\/script/gi, "<\\/script")}</script></body></html>`,
].join("")

const entities = { "&": "&amp;", '"': "&quot;", "<": "&lt;", ">": "&gt;" }
const srcdoc = application.replace(/[&"<>]/g, (character) => entities[character])
const widgetId = "9c59c89c-d339-4dc7-b890-4e268f45c28b"
const position = { col: 0, row: 0, sizeX: 24, sizeY: 20, mobileHeight: 20 }

// The system HTML Card keeps the dashboard import self-contained. The iframe
// isolates the application's styles and uses ThingsBoard's same-origin REST and WebSocket APIs.
const dashboard = {
  title: "SmartRoom Mini",
  image: null,
  mobileHide: false,
  mobileOrder: null,
  configuration: {
    description: "Giám sát môi trường, điều khiển ESP32 và quản lý cảnh báo (UTC+7).",
    widgets: {
      [widgetId]: {
        id: widgetId,
        typeFullFqn: "system.cards.html_card",
        type: "static",
        ...position,
        config: {
          title: "SmartRoom Mini",
          showTitle: false,
          showTitleIcon: false,
          dropShadow: false,
          enableFullscreen: false,
          backgroundColor: "#150d09",
          padding: "0px",
          borderRadius: "0px",
          datasources: [],
          settings: {
            cardCss: "iframe.smartroom-dashboard { display: block; width: 100%; height: 100%; border: 0; }",
            cardHtml: `<iframe class="smartroom-dashboard" title="SmartRoom Mini Dashboard" srcdoc="${srcdoc}"></iframe>`,
          },
        },
      },
    },
    states: {
      default: {
        name: "SmartRoom Mini",
        root: true,
        layouts: {
          main: {
            widgets: { [widgetId]: position },
            gridSettings: { layoutType: "default", columns: 24, margin: 0, outerMargin: false, autoFillHeight: true, mobileAutoFillHeight: true },
          },
        },
      },
    },
    entityAliases: {},
    filters: {},
    settings: { showDashboardTimewindow: false, showDashboardExport: true, stateControllerId: "entity" },
    timewindow: {
      timezone: TIME_ZONE,
      selectedTab: 1,
      history: { historyType: 0, timewindowMs: 86_400_000, interval: 5_000 },
      aggregation: { type: "NONE", limit: SAMPLE_LIMIT },
    },
  },
  name: "SmartRoom Mini",
  resources: [],
}

const destination = new URL("../dashboards/smartroom_main_dashboard.json", import.meta.url)
await writeFile(destination, JSON.stringify(dashboard, null, 2) + "\n")
console.log(`Exported ${fileURLToPath(destination)}`)
