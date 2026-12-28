export async function ask(prompt, model, signal) {
    const output = document.getElementById("output");
    output.textContent = "";
    const response = await fetch("/chat/stream", {
        method: "POST", signal,
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({messages: [{role: "user", content: prompt}], model})
    });
    if (!response.ok || !response.body ||
        !response.headers.get("content-type")?.startsWith("text/event-stream")) {
        throw new Error("响应不可用");
    }
    const reader = response.body.pipeThrough(new TextDecoderStream("utf-8", {fatal:true})).getReader();
    let buffer = "", complete = false;
    try {
        while (true) {
            const {value, done} = await reader.read();
            if (done) throw new Error("流提前结束");
            const frames = (buffer + value).split(/\r?\n\r?\n/);
            buffer = frames.pop();
            for (const frame of frames) {
                const data = frame.split(/\r?\n/).filter(x => x.startsWith("data:"))
                    .map(x => x.slice(5).replace(/^ /, "")).join("\n");
                if (!data) continue;
                if (data === "[DONE]" && complete) return;
                if (data === "[DONE]" || complete) throw new Error("结束顺序错误");
                const part = JSON.parse(data);
                if (part.type === "error") throw new Error(part.message);
                if (part.type === "delta" && typeof part.content === "string") {
                    output.textContent += part.content;
                } else if (part.type === "done" && output.textContent.trim() &&
                           [...output.textContent].length === part.content_length) {
                    complete = true;
                } else {
                    throw new Error("事件或长度异常");
                }
            }
        }
    } finally {
        await reader.cancel();
    }
}
