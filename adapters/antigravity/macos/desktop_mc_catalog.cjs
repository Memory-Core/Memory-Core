"use strict";

const fs = require("node:fs");
const path = require("node:path");

const MCP = "memory_control";
const DEADLINE = 2500;

function findService() {
    const selectors = '[data-testid="agent-input-box"],[data-testid="conversation-view"],'
        + '[data-testid="home-greeting"],[data-testid="new-conversation-button"]';
    for (const anchor of document.querySelectorAll(selectors)) {
        const key = Object.keys(anchor).find(name => name.startsWith("__reactFiber$"));
        for (let fiber = key && anchor[key]; fiber; fiber = fiber.return) {
            for (let context = fiber.dependencies?.firstContext; context; context = context.next) {
                const service = context.memoizedValue;
                if (typeof service?.getTokenBase === "function"
                    && typeof service?.getCascadeTrajectory === "function") {
                    return service;
                }
            }
        }
    }
    throw new Error("service_missing");
}

async function nativeCatalog(model) {
    return this(async client => {
        const raw = await client.getAvailableModels({
            $typeName: "exa.language_server_pb.GetAvailableModelsRequest",
            forceRefresh: false,
        });
        const config = await client.getMendelFlags({
            $typeName: "exa.language_server_pb.GetMendelFlagsRequest",
        });
        const flags = config.experimentConfig?.experiments;
        if (!Array.isArray(flags)) throw new Error("catalog_schema_invalid");
        const variant = flags.find(flag => flag.keyString === "checkpoint-variant" && !flag.disabled)
            ?.payload?.value;
        const key = "CASCADE_USE_EXPERIMENT_CHECKPOINTER";
        const inventory = raw.response ?? raw;
        if (!inventory.models || typeof inventory.models !== "object") throw new Error("catalog_schema_invalid");
        const shared = inventory.sharedModelExperiments?.experiments ?? inventory.sharedModelExperiments ?? {};
        return Object.entries(inventory.models ?? {}).flatMap(([slug, details]) => {
            if (details.model !== model) return [];
            const options = {...shared, ...details.modelExperiments?.experiments};
            const selected = typeof variant === "string" && options[key + "/" + variant]
                ? key + "/" + variant : key;
            const value = options[selected]?.value?.value;
            const checkpoint = typeof value === "string" ? JSON.parse(value) : {};
            return [{
                model, slug, variant: variant ?? null, selected_config: selected, capacity: details.maxTokens,
                configured_limit: Number(checkpoint.max_token_limit) || null,
                enabled: checkpoint.enabled === true, sync: checkpoint.is_sync === true,
            }];
        });
    });
}

async function nativeMcp(operation, serverName) {
    const service = findService();
    if (operation === "refresh-mc") {
        await service.refreshMcpServers({serverName, shallow: false});
    }
    const response = await service.getMcpServerStates();
    const states = response.states ?? [];
    const server = Array.isArray(states)
        ? states.find(item => item.spec?.serverName === serverName)
        : states[serverName];
    return {
        refresh_requested: operation === "refresh-mc",
        found: Boolean(server),
        state: typeof server?.state === "object" ? server.state.case ?? null : server?.state ?? server?.status ?? null,
        fields: Object.keys(server ?? {}),
        tools: (server?.tools ?? server?.toolStates ?? []).map(
            tool => tool.name ?? tool.tool?.name
        ).filter(name => typeof name === "string" && /^(?:recall|status|prepare|source|submit)$/.test(name)),
    };
}

async function renderer(probe) {
    const dataRoot = process.platform === "darwin"
        ? path.join(require("node:os").homedir(), "Library", "Application Support")
        : process.env.APPDATA;
    const portFile = path.join(dataRoot, "Antigravity", "DevToolsActivePort");
    const port = Number(fs.readFileSync(portFile, "utf8").split(/\r?\n/, 1)[0]);
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Invalid desktop port");
    const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`, {
        signal: AbortSignal.timeout(DEADLINE),
    })).json();
    const target = targets.find(item => item.type === "page" && /^https:\/\/127\.0\.0\.1:\d+\//.test(item.url));
    const url = new URL(target?.webSocketDebuggerUrl ?? "");
    if (url.protocol !== "ws:" || url.hostname !== "127.0.0.1" || Number(url.port) !== port) {
        throw new Error("Desktop renderer is unavailable");
    }
    const socket = new WebSocket(url);
    try {
        await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(new Error("Desktop renderer connection expired")), DEADLINE);
            socket.onopen = () => { clearTimeout(timer); resolve(); };
            socket.onerror = () => { clearTimeout(timer); reject(new Error("Desktop renderer connection failed")); };
        });
        let sequence = 0;
        const call = (method, params) => new Promise((resolve, reject) => {
            const id = ++sequence;
            const timer = setTimeout(() => reject(new Error("Desktop request expired")), DEADLINE);
            const receive = event => {
                const message = JSON.parse(event.data);
                if (message.id !== id) return;
                clearTimeout(timer);
                socket.removeEventListener("message", receive);
                if (message.error || message.result?.exceptionDetails) {
                    const description = message.result?.exceptionDetails?.exception?.description ?? "";
                    const stage = /^Error: (service_missing|catalog_schema_invalid)\b/.exec(description)?.[1];
                    reject(new Error(stage ?? "native_request_failed"));
                }
                else resolve(message.result);
            };
            socket.addEventListener("message", receive);
            socket.send(JSON.stringify({id, method, params}));
        });
        try {
            return await probe(call);
        } catch (error) {
            if (["service_missing", "catalog_schema_invalid"].includes(error.message)) throw error;
            throw new Error(process.argv[2] === "catalog" ? "catalog_rpc_failed" : "mcp_rpc_failed");
        }
    } finally {
        socket.close();
    }
}

async function main() {
    const [operation, value] = process.argv.slice(2);
    if (operation === "catalog") {
        const model = Number(value);
        if (!Number.isSafeInteger(model) || model <= 0) throw new Error("invalid_model");
        return renderer(async call => {
            const capabilities = await call("Runtime.evaluate", {
                expression: `(() => { const service = (${findService.toString()})(); return {
                    named: typeof service.getAvailableModels === "function" && typeof service.getMendelFlags === "function",
                    legacy: /Antigravity\\/2\\.35\\.2(?:\\.0)?(?: |$)/.test(navigator.userAgent)
                }; })()`, returnByValue: true,
            });
            const supported = capabilities.result.value;
            if (supported?.named) {
                const result = await call("Runtime.evaluate", {
                    expression: `(() => { const service = (${findService.toString()})(); return (${nativeCatalog.toString()}).call(fn => fn(service), ${model}); })()`,
                    returnByValue: true, awaitPromise: true,
                });
                return result.result.value;
            }
            // This compatibility reader was verified against exactly 2.35.2.
            // New versions must expose both named reads. An account's model
            // enabled flag alone is insufficient to authorize a checkpoint.
            if (!supported?.legacy) throw new Error("service_missing");
            const method = await call("Runtime.evaluate", {
                expression: `(${findService.toString()})().getTokenBase`,
            });
            const properties = objectId => call("Runtime.getProperties", {objectId, ownProperties: true});
            const methodProperties = await properties(method.result.objectId);
            const scopes = await properties(methodProperties.internalProperties.find(
                item => item.name === "[[Scopes]]"
            ).value.objectId);
            const closure = scopes.result.find(item => item.value?.description === "Closure (qob)");
            const members = await properties(closure.value.objectId);
            const transport = members.result.find(item => item.name === "f" && item.value?.type === "function");
            const response = await call("Runtime.callFunctionOn", {
                objectId: transport.value.objectId, functionDeclaration: nativeCatalog.toString(),
                arguments: [{value: model}], returnByValue: true, awaitPromise: true,
            });
            return response.result.value;
        });
    }
    if (operation === "mcp-status" || operation === "refresh-mc") {
        return renderer(async call => {
            const response = await call("Runtime.evaluate", {
                expression: `(async()=>{${findService.toString()}; return (${nativeMcp.toString()})(${JSON.stringify(operation)},${JSON.stringify(MCP)});})()`,
                returnByValue: true, awaitPromise: true,
            });
            return response.result.value;
        });
    }
    throw new Error("unknown_operation");
}

main().then(result => console.log(JSON.stringify(result))).catch(error => {
    const stages = ["invalid_model", "unknown_operation", "service_missing", "catalog_rpc_failed", "catalog_schema_invalid", "mcp_rpc_failed"];
    console.error(stages.includes(error.message) ? error.message : "renderer_unavailable");
    process.exitCode = 1;
});
