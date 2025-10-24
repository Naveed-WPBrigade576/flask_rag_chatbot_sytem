// static/chat.js
document.addEventListener("DOMContentLoaded", function () {
    const sendBtn = document.getElementById("send-btn");
    const input = document.getElementById("message-input");
    const box = document.getElementById("chat-box");
  
    function appendLine(role, text) {
      const div = document.createElement("div");
      div.innerHTML = `<strong>(${role})</strong> ${text}`;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }
  
    sendBtn.addEventListener("click", async () => {
      const msg = input.value.trim();
      if (!msg) return;
      appendLine("user", msg);
      input.value = "";
      // send to backend
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: msg })
        });
        const data = await res.json();
        if (data.reply) {
          appendLine("bot", data.reply);
        } else if (data.error) {
          appendLine("bot", "Error: " + data.error);
        }
      } catch (e) {
        appendLine("bot", "Network error.");
        console.error(e);
      }
    });
  
    // Enter to send
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        sendBtn.click();
      }
    });
  });
  