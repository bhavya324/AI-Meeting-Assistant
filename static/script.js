async function startRecording() {
    try {
        const res = await fetch("/start");
        const data = await res.json();

        console.log("START:", data);

        document.getElementById("transcript").innerText = "🎤 Recording...";
        document.getElementById("summary").innerText = "";

    } catch (err) {
        console.error(err);
        alert("❌ Failed to start recording");
    }
}

async function stopRecording() {
    try {
        document.getElementById("transcript").innerText = "⏳ Processing...";
        document.getElementById("summary").innerText = "⏳ Generating summary...";

        const res = await fetch("/stop");

        // 🔥 check if server crashed
        if (!res.ok) {
            throw new Error("Server not responding");
        }

        const data = await res.json();
        console.log("STOP:", data);

        // 🔥 handle backend errors
        if (data.error) {
            document.getElementById("transcript").innerText = "❌ Error: " + data.error;
            document.getElementById("summary").innerText = "";
            return;
        }

        document.getElementById("transcript").innerText = data.transcript || "No transcript";
        document.getElementById("summary").innerText = data.summary || "No summary";

    } catch (err) {
        console.error(err);

        document.getElementById("transcript").innerText = "❌ Server crashed or not reachable";
        document.getElementById("summary").innerText = "";

        alert("⚠️ Backend error. Check terminal.");
    }
}