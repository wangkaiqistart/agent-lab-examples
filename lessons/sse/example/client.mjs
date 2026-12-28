export async function ask(prompt, model, signal) {
    const output = document.getElementById("output");
    output.textContent = "";
    const response = await fetch("/chat/stream", {
        method: "POST", signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: [{ role: "user", content: prompt }], model })
    });
    if (!response.ok || !response.body) throw new Error("请求失败");
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    try {
        for (;;) {
            const {done, value} = await reader.read();
            if (done) throw new Error("没有收到结束标记");
            buffer += value;
            const frames = buffer.split(/\r?\n\r?\n/);
            buffer = frames.pop();
            for (const frame of frames) {
                const data = frame.split(/\r?\n/).filter(line => line.startsWith("data:"))
                    .map(line => line.slice(5).trimStart()).join("\n");
                if (!data) continue;
                if (data === "[DONE]") return;
                const event = JSON.parse(data);
                if (event.type === "error") throw new Error(event.message);
                if (event.type === "delta") output.textContent += event.content;
            }
        }
    } finally {
        await reader.cancel();
    }
}
