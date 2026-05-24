function toggleSidebar() {
  document.getElementById("ui-layout").classList.toggle("collapsed");
}

const chatBox = document.getElementById("chat-box");
const chatForm = document.getElementById("chat-form");
const chatContainer = document.querySelector(".chat-container");
const sessionId = document.getElementById("ui-layout").dataset.sessionid;

if (typeof marked !== "undefined") {
    marked.setOptions({
        breaks: true,
        gfm: true,
    });
}

// Auto-resize the textarea

chatBox.addEventListener("input", function () {
  this.style.height = "auto";
  this.style.height = this.scrollHeight + "px";
});

// function to append the user's message
function appendUserMessage(message) {
  let user_div = document.createElement("div");
  user_div.classList.add("user-message");
  user_div.textContent = message;
  chatContainer.appendChild(user_div);
  chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Handling the streaming response from FASTAPI
async function streamAIResponse(user_message, ai_div) {
  try {
    
    const response = await fetch("http://127.0.0.1:8000/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: user_message,
        session_id: sessionId
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP Error while fetching chat api: ${response.status}`)
    }

    // pipeline to decode raw binary data to readable format
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();

    let fullText = "";
    let renderScheduled = false;

    // creating a raw text node in memory without HTML and css for showing text on UI faster and efficiently.
    const tempNode = document.createTextNode("");
    ai_div.appendChild(tempNode);


    const renderMarkdown = () => {
      renderScheduled = false;

      if (typeof marked !== "undefined") {
        ai_div.innerHTML = marked.parse(fullText);
      } else{
        ai_div.textContent = fullText;
      }

      chatContainer.scrollTop = chatContainer.scrollHeight;
    };


    while (true) {

      const { value, done } = await reader.read();

      if (done) break;

      fullText += value;

      tempNode.textContent = fullText;

      if (!renderScheduled) {
        renderScheduled = true;

        requestAnimationFrame(renderMarkdown);
      }
    }

    // parsing to markdown once all the raw data is received from backend
    renderMarkdown();

  } catch (error) {
      console.error("Streaming Error:", error);

      ai_div.innerHTML = `
        <p style="color:red;">
          Failed to stream response.
        </p>
      `;
  }
}

// The main send function (Handles both Enter Key & Button Click)
function handleSendMessage(e) {
  e.preventDefault();

  // check the message length per session before sending the message to backend to limit 100 mssgs.
  if (limitBlockForm()) {
    return;
  }

  const user_message = chatBox.value.trim();
  if (user_message === "") return;

  chatBox.value = "";
  chatBox.style.height = "auto";

  // Append user message to UI
  appendUserMessage(user_message);

  // --- creating ann addinf ai-wrapper div ---
  let wrapper_div = document.createElement("div");
  wrapper_div.classList.add("ai-message-wrapper");

  let avatar_div = document.createElement("div");
  avatar_div.classList.add("ai-avatar");

  let avatar_img = document.createElement("img");
  avatar_img.src = "../static/avatar.png";
  avatar_img.height = "30";
  avatar_img.width = "30";
  avatar_img.alt = "AI Avatar";
  avatar_div.appendChild(avatar_img);

  let ai_div = document.createElement("div");
  ai_div.classList.add("ai-message", "markdown-body");

  // Assemble and append to chat
  wrapper_div.appendChild(avatar_div);
  wrapper_div.appendChild(ai_div);
  chatContainer.appendChild(wrapper_div);
  chatContainer.scrollTop = chatContainer.scrollHeight;

  streamAIResponse(user_message, ai_div);

}

function limitBlockForm() {

  const userMssg = document.querySelectorAll('.chat-container .user-message').length;
  const aiMssg = document.querySelectorAll('.chat-container .ai-message-wrapper').length;

  const total_msg_count = userMssg + aiMssg;

  if (total_msg_count >= 100) {
    let p = document.createElement('p')
    let chatInput = document.querySelector('.chat-input')
    p.classList.add('limit-info')
    p.innerText = "You exhausted current session message length, please start a new chat."
    chatForm.style.display = "none";
    chatInput.appendChild(p)
    
    return true;
  }

  return false;
}

// Triggers when the submit button is clicked
chatForm.addEventListener("submit", handleSendMessage);

// Triggers when enter is pressed (without Shift)
chatBox.addEventListener("keydown", function (e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSendMessage(e);
  }
});

// handles deletion of chat
function deleteChat(sessionId) {

  fetch("http://127.0.0.1:8000/api/chat/delete", {
    method: 'POST',
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ session_id: sessionId }),
  }
  ).then(response => {
    if (response.status === 200) {
      window.location.href = "/fingent"
    } else {
      console.log(`Unable to delete session ${sessionId}`)
    }
  })
}