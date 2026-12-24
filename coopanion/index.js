import { createRequire } from "node:module"
import { dirname, join } from "node:path"
import { Client } from "@modelcontextprotocol/sdk/client/index.js"
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js"
import describe from "./describe.json" with { type: "json" }

const require = createRequire(import.meta.url)
const maxImageBytes = 8 * 1024 * 1024

function convertResult(result) {
  const text = []
  const blobs = []
  for (const item of result.content) {
    if (item.type === "text") {
      text.push(item.text)
    } else if (item.type === "image" && item.mimeType === "image/png"
        && item.data.length <= Math.ceil(maxImageBytes / 3) * 4) {
      blobs.push({
        bytes: Buffer.from(item.data, "base64"),
        mime: item.mimeType,
        name: "bilibili-card.png",
        fallbackText: "B 站视频卡片，请查看工具结果中的本机保存路径。",
      })
    }
  }
  return {
    text: text.join("\n") || (blobs.length ? "已生成 B 站卡片。" : "没有返回可显示的结果。"),
    ...(blobs.length ? { blobs } : {}),
    ...(result.isError ? { failed: true } : {}),
  }
}

function create() {
  let pending
  let controller
  let mounted = false

  async function connect(signal) {
    const bootstrap = join(dirname(require.resolve("lizi-bli/package.json")), "mcp_bootstrap.py")
    const client = new Client({ name: "cortico-world-lizi-bli", version: "1.0.0" })
    const env = Object.fromEntries(
      ["BILI_CONFIG", "BILI_DATA_DIR"].filter(key => process.env[key]).map(key => [key, process.env[key]]),
    )
    try {
      await client.connect(new StdioClientTransport({
        command: "py",
        args: ["-3", bootstrap],
        env,
        stderr: "ignore",
      }), { signal, timeout: 180_000 })
      return client
    } catch (error) {
      await client.close()
      throw error
    }
  }

  async function invoke(name, args, context) {
    if (!mounted) return { text: "Bilibili World 尚未启动。", failed: true }
    const signal = context?.signal
    if (signal?.aborted) return { text: "操作已取消。", failed: true }
    if (!pending) {
      controller = new AbortController()
      const connecting = connect(controller.signal)
      pending = connecting
      connecting.catch(() => {
        if (pending === connecting) pending = undefined
      })
    }
    try {
      const client = await pending
      const result = await client.callTool(
        { name: name.slice("lizi_".length), arguments: args },
        undefined,
        { signal, timeout: 180_000 },
      )
      return convertResult(result)
    } catch {
      return { text: "B 站工具没有完成。请检查 Python 3.10+、Python Launcher 和网络，首次运行需要安装依赖。", failed: true }
    }
  }

  return {
    id: "lizi-bli",
    envPromptVars: () => ({}),
    async start() { mounted = true },
    async stop() {
      mounted = false
      const previous = pending
      pending = undefined
      controller?.abort()
      controller = undefined
      const client = await previous?.catch(() => undefined)
      await client?.close()
    },
    tools: () => describe.tools.map(tool => ({
      ...tool,
      handler: (args, context) => invoke(tool.name, args, context),
    })),
  }
}

export default {
  id: "lizi-bli",
  label: "Bilibili 解析",
  defaults: () => ({ enabled: false }),
  create,
  describe,
}
