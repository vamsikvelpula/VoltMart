(function () {
  const widget = document.createElement("div");
  widget.innerHTML = `
    <button id="chatbot-launcher" type="button" aria-label="Chat with us">
      <span class="chatbot-launcher-icon">💬</span>
      <span class="chatbot-launcher-text">
        <strong class="chatbot-launcher-primary">Chat with us</strong>
        <small class="chatbot-launcher-secondary">We're online</small>
      </span>
    </button>
    <div id="chatbot-window" hidden role="dialog" aria-label="Virtual Assistant">
      <div class="chatbot-header">
        <div class="chatbot-header-left">
          <div class="chatbot-avatar">VA</div>
          <div>
            <div class="chatbot-title">Virtual Assistant</div>
            <div class="chatbot-status"><span class="dot"></span> Online now</div>
          </div>
        </div>
        <div class="chatbot-header-actions">
          <button id="chatbot-min" type="button" aria-label="Minimize" title="Minimize">─</button>
          <button id="chatbot-close" type="button" aria-label="Close" title="Close">✕</button>
        </div>
      </div>
      <div id="chatbot-messages"></div>
      <div id="chatbot-actions"></div>
      <form id="chatbot-form" autocomplete="off">
        <input id="chatbot-input" placeholder="Type your message..." autocomplete="off">
        <button type="submit" aria-label="Send">➤</button>
      </form>
      <div class="chatbot-foot">Powered by VoltMart Assistant</div>
    </div>
  `;
  document.body.appendChild(widget);

  const launcher = document.getElementById("chatbot-launcher");
  const win = document.getElementById("chatbot-window");
  const minBtn = document.getElementById("chatbot-min");
  const closeBtn = document.getElementById("chatbot-close");
  const messages = document.getElementById("chatbot-messages");
  const actions = document.getElementById("chatbot-actions");
  const form = document.getElementById("chatbot-form");
  const input = document.getElementById("chatbot-input");

  let state = "idle";
  let pendingUsername = null;

  function currentUser() {
    try { return JSON.parse(localStorage.getItem("voltmart_user")); } catch (e) { return null; }
  }

  const HISTORY_KEY = "voltmart_chat_history";

  function saveHistory() {
    // Persist all currently visible (non-typing) messages
    const items = [];
    messages.querySelectorAll(".chatbot-msg:not(.chatbot-typing)").forEach(el => {
      items.push(el.outerHTML);
    });
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(items)); } catch (e) {}
  }
  function restoreHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      if (!raw) return false;
      const items = JSON.parse(raw);
      if (!Array.isArray(items) || items.length === 0) return false;
      messages.innerHTML = items.join("");
      messages.scrollTop = messages.scrollHeight;
      return true;
    } catch (e) { return false; }
  }
  function clearHistory() {
    try { localStorage.removeItem(HISTORY_KEY); } catch (e) {}
    messages.innerHTML = "";
  }

  function appendMsg(text, who) {
    const d = document.createElement("div");
    d.className = "chatbot-msg " + who;
    d.textContent = text;
    messages.appendChild(d);
    messages.scrollTop = messages.scrollHeight;
    saveHistory();
  }
  function userMsg(t) { appendMsg(t, "user"); }
  function botMsg(t) { appendMsg(t, "bot"); }

  function showTyping() {
    const t = document.createElement("div");
    t.className = "chatbot-msg bot chatbot-typing";
    t.id = "chatbot-typing";
    t.innerHTML = "<span></span><span></span><span></span>";
    messages.appendChild(t);
    messages.scrollTop = messages.scrollHeight;
  }
  function hideTyping() {
    const t = document.getElementById("chatbot-typing");
    if (t) t.remove();
  }
  function botReply(text, delay = 700) {
    showTyping();
    setTimeout(() => { hideTyping(); botMsg(text); }, delay);
  }
  function botReplies(texts, baseDelay = 700) {
    let d = 0;
    texts.forEach((t, i) => {
      d += baseDelay;
      setTimeout(() => {
        if (i === 0) showTyping();
        else { /* show typing again briefly */ showTyping(); }
        setTimeout(() => { hideTyping(); botMsg(t); }, baseDelay);
      }, d - baseDelay);
    });
  }

  function clearActions() { actions.innerHTML = ""; }
  function setChips(chips) {
    clearActions();
    chips.forEach(([label, cb]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chatbot-chip";
      b.textContent = label;
      b.onclick = () => { userMsg(label); clearActions(); cb(); };
      actions.appendChild(b);
    });
  }

  // ---- Conversation flows ----

  function showGreeting() {
    const u = currentUser();
    const greet = u
      ? `Hi ${u.name}! 👋 Welcome back. Pick an option below — or ask me a data question (e.g. "top 5 smartphone brands by revenue").`
      : `Hi there! 👋 I'm your VoltMart Virtual Assistant. Pick an option below — or ask me a data question (e.g. "how many gold customers in USA?").`;
    botReply(greet, 400);
    setTimeout(() => showMainMenu(), 1200);
  }

  function showMainMenu() {
    const u = currentUser();
    const chips = [
      ["📱 Shop Mobile", () => topic("mobile")],
      ["💻 Shop Laptops", () => topic("laptops")],
      ["📡 Internet & 5G", () => topic("internet")],
      ["🎧 Accessories", () => topic("accessories")],
      ["📦 Track an order", () => topic("track")],
      ["💬 Speak to an agent", () => topic("agent")],
    ];
    if (u) {
      chips.push(["🚪 Sign out", () => { userMsg("Sign out"); doLogout(); }]);
    } else {
      chips.push(["🔑 Sign in", () => askCustomerType()]);
    }
    setChips(chips);
  }

  function topic(kind) {
    if (kind === "mobile") {
      botReply("We have iPhone 15 Pro, Galaxy S24 Ultra, Pixel 8, and OnePlus 12 in stock — starting at $699.", 600);
      setTimeout(() => setChips([
        ["Browse smartphones", () => { window.location = "category.html?c=Smartphones"; }],
        ["Back to menu", () => { userMsg("Back to menu"); clearActions(); showMainMenu(); }],
      ]), 1400);
    } else if (kind === "laptops") {
      botReply("Top picks: MacBook Pro 14\", Dell XPS 15, ThinkPad X1 Carbon, HP Spectre x360.", 600);
      setTimeout(() => setChips([
        ["Browse laptops", () => { window.location = "category.html?c=Laptops"; }],
        ["Back to menu", () => { userMsg("Back to menu"); clearActions(); showMainMenu(); }],
      ]), 1400);
    } else if (kind === "internet") {
      botReply("Home Internet from $50/mo (100 Mbps) up to 1 Gbps fiber. 5G hotspot plans available.", 600);
      setTimeout(() => setChips([
        ["See plans", () => { window.location = "category.html?c=Internet"; }],
        ["Back to menu", () => { userMsg("Back to menu"); clearActions(); showMainMenu(); }],
      ]), 1400);
    } else if (kind === "accessories") {
      botReply("Earbuds, chargers, cases, mice — from $19.99.", 600);
      setTimeout(() => setChips([
        ["Browse accessories", () => { window.location = "category.html?c=Accessories"; }],
        ["Back to menu", () => { userMsg("Back to menu"); clearActions(); showMainMenu(); }],
      ]), 1400);
    } else if (kind === "track") {
      const u = currentUser();
      if (u && u.customer_id) {
        // Already signed in — pull their orders straight from the DB
        askRag("Show my 5 most recent orders with product, date, status and amount.");
      } else {
        botReply("To track an order, please sign in to your account first.", 600);
        setTimeout(() => setChips([
          ["Sign in", () => askCustomerType()],
          ["Back to menu", () => { userMsg("Back to menu"); clearActions(); showMainMenu(); }],
        ]), 1400);
      }
    } else if (kind === "agent") {
      botReply("All agents are currently busy. Average wait time is about 4 minutes. Would you like to wait?", 600);
      setTimeout(() => setChips([
        ["Yes, hold for an agent", () => { userMsg("Yes, hold for an agent"); botReply("Thanks! You're #3 in queue. We'll connect you shortly..."); }],
        ["No, I'll try later", () => { userMsg("No"); botReply("No problem! Anything else?"); setTimeout(showMainMenu, 1200); }],
      ]), 1400);
    }
  }

  function askCustomerType() {
    botReply("Sure — are you a new or existing customer?", 500);
    setTimeout(() => setChips([
      ["👤 Existing customer", () => {
        botReply("Great! Taking you to the sign-in page...", 400);
        setTimeout(() => { window.location = "login.html"; }, 1100);
      }],
      ["✨ New customer", () => {
        botReply("Welcome! Let's get you signed up.", 400);
        setTimeout(() => { window.location = "signup.html"; }, 1100);
      }],
    ]), 1100);
  }

  function doLogout() {
    localStorage.removeItem("voltmart_user");
    clearHistory();
    botReply("You've been signed out. Your conversation will be here next time you sign in.", 400);
    setTimeout(() => { window.location = "index.html"; }, 1500);
  }

  // ---- Free-text input ----
  function handle(text) {
    const t = text.toLowerCase();
    if (state === "awaiting_username") {
      pendingUsername = text;
      botReply("Got it. Now please enter your password:", 400);
      input.type = "password";
      state = "awaiting_password";
      return;
    }
    if (state === "awaiting_password") {
      input.type = "text";
      // Validate against the real /login endpoint
      fetch("http://localhost:5050/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: pendingUsername, password: text }),
      }).then(r => r.json().then(data => ({ ok: r.ok && data.ok, data })))
        .then(({ ok, data }) => {
          if (ok) {
            localStorage.setItem("voltmart_user", JSON.stringify(data.user));
            botReply(`Welcome back, ${data.user.name}! Logging you in...`, 400);
            setTimeout(() => { window.location = "index.html"; }, 1200);
          } else {
            botReply("Sorry, those credentials don't match. Please try again.", 400);
            setTimeout(() => setChips([
              ["Try again", () => { state = "awaiting_username"; botReply("Please enter your username:"); input.focus(); }],
              ["Back to menu", () => { state = "idle"; clearActions(); showMainMenu(); }],
            ]), 1100);
          }
        }).catch(() => {
          botReply("Login service is unreachable. Please try again later.", 400);
        });
      state = "idle";
      pendingUsername = null;
      return;
    }

    if (["hi", "hello", "hey", "start", "menu"].includes(t)) {
      showGreeting();
      return;
    }
    if (t.includes("phone") || t.includes("mobile") || t.includes("smartphone")) { topic("mobile"); return; }
    if (t.includes("laptop")) { topic("laptops"); return; }
    if (t.includes("internet") || t.includes("5g") || t.includes("wifi")) { topic("internet"); return; }
    if (t.includes("accessor") || t.includes("charger") || t.includes("case")) { topic("accessories"); return; }
    if (t.includes("track") || t.includes("order")) { topic("track"); return; }
    if (t.includes("agent") || t.includes("human") || t.includes("representative")) { topic("agent"); return; }
    if (t === "login" || t === "sign in" || t === "signin") { askCustomerType(); return; }
    if (t === "logout" || t === "sign out") { doLogout(); return; }

    // Free text → try the RAG backend
    askRag(text);
  }

  function formatCell(col, val) {
    if (val === null || val === undefined || val === "") return "—";
    const c = String(col).toLowerCase();
    // money columns
    if (/(price|amount|revenue|total|spend|paid|due|cost)/.test(c)) {
      const n = Number(val);
      if (!isNaN(n)) return "$" + n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    // dates → YYYY-MM-DD
    if (/date/.test(c) && /\d{4}-\d{2}-\d{2}/.test(String(val))) {
      return String(val).slice(0, 10);
    }
    return String(val);
  }

  function renderTable(columns, rows) {
    const MAX_ROWS = 10;
    const wrap = document.createElement("div");
    wrap.className = "chatbot-msg bot chatbot-table-wrap";
    const table = document.createElement("table");
    table.className = "chatbot-table";
    const thead = document.createElement("thead");
    const trh = document.createElement("tr");
    columns.forEach(c => {
      const th = document.createElement("th");
      th.textContent = String(c).toLowerCase().replace(/_/g, " ");
      trh.appendChild(th);
    });
    thead.appendChild(trh);
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    rows.slice(0, MAX_ROWS).forEach(r => {
      const tr = document.createElement("tr");
      r.forEach((v, i) => {
        const td = document.createElement("td");
        td.textContent = formatCell(columns[i], v);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    if (rows.length > MAX_ROWS) {
      const more = document.createElement("div");
      more.className = "chatbot-table-more";
      more.textContent = `+ ${rows.length - MAX_ROWS} more`;
      wrap.appendChild(more);
    }
    messages.appendChild(wrap);
    messages.scrollTop = messages.scrollHeight;
    saveHistory();
  }

  async function askRag(question) {
    showTyping();
    try {
      const res = await fetch("http://localhost:5050/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, user: currentUser() }),
      });
      hideTyping();
      if (!res.ok) {
        botMsg("I couldn't reach the data assistant. Make sure the RAG server is running on port 5050.");
        return;
      }
      const data = await res.json();
      if (data.error) {
        botMsg("Sorry, I had trouble answering that: " + data.error);
        return;
      }
      botMsg(data.answer);
      if (data.kind === "data" && Array.isArray(data.rows) && data.rows.length > 0) {
        renderTable(data.columns, data.rows);
      }
    } catch (e) {
      hideTyping();
      botMsg("I couldn't reach the data assistant (" + e.message + "). Is the RAG server running on port 5050?");
    }
  }

  form.onsubmit = (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    userMsg(text);
    input.value = "";
    setTimeout(() => handle(text), 200);
  };

  function setLauncherMode(mode) {
    // mode: "full" (Chat with us / We're online) or "compact" (Live chat)
    if (mode === "compact") {
      launcher.classList.add("compact");
      launcher.querySelector(".chatbot-launcher-primary").textContent = "Live chat";
      launcher.querySelector(".chatbot-launcher-secondary").style.display = "none";
    } else {
      launcher.classList.remove("compact");
      launcher.querySelector(".chatbot-launcher-primary").textContent = "Chat with us";
      const sec = launcher.querySelector(".chatbot-launcher-secondary");
      sec.textContent = "We're online";
      sec.style.display = "";
    }
  }

  async function fetchServerHistory() {
    const u = currentUser();
    if (!u || !u.customer_id) return false;
    try {
      const res = await fetch(`http://localhost:5050/history?customer_id=${u.customer_id}`);
      if (!res.ok) return false;
      const data = await res.json();
      const items = data.history || [];
      if (items.length === 0) return false;
      // Render past turns into the chat
      messages.innerHTML = "";
      items.slice(-40).forEach(it => {
        const div = document.createElement("div");
        div.className = "chatbot-msg " + (it.role === "assistant" ? "bot" : "user");
        div.textContent = it.content;
        messages.appendChild(div);
      });
      messages.scrollTop = messages.scrollHeight;
      saveHistory(); // mirror to localStorage so refresh keeps it
      return true;
    } catch (e) { return false; }
  }

  async function openChat(e) {
    if (e) e.preventDefault();
    win.classList.remove("chatbot-hidden");
    win.hidden = false;
    launcher.classList.add("chatbot-hidden");
    if (!messages.hasChildNodes()) {
      // 1. Try server-side history (preserved across signouts)
      const fromServer = await fetchServerHistory();
      // 2. Else local history (preserved across refreshes for guests)
      const fromLocal = fromServer || restoreHistory();
      // 3. Else fresh greeting
      if (!fromServer && !fromLocal) showGreeting();
    }
    setTimeout(() => input.focus(), 100);
  }
  function minimizeChat(e) {
    if (e) { e.preventDefault(); e.stopPropagation(); }
    win.classList.add("chatbot-hidden");
    win.hidden = true;
    setLauncherMode("full");
    launcher.classList.remove("chatbot-hidden");
  }
  function closeChat(e) {
    if (e) { e.preventDefault(); e.stopPropagation(); }
    // Just hide — keep conversation persisted so it survives a refresh.
    // History is only cleared when the user signs out.
    win.classList.add("chatbot-hidden");
    win.hidden = true;
    launcher.classList.add("chatbot-hidden");
    actions.innerHTML = "";
    state = "idle";
    pendingUsername = null;
    input.type = "text";
    input.value = "";
    setLauncherMode("full");
  }
  launcher.addEventListener("click", openChat);
  minBtn.addEventListener("click", minimizeChat);
  closeBtn.addEventListener("click", closeChat);
  console.log("[chatbot] handlers attached", { closeBtn, minBtn, launcher });

  // Inject "Need help? Chat with us" link into every footer
  document.querySelectorAll(".footer").forEach(f => {
    const help = document.createElement("a");
    help.href = "#";
    help.className = "footer-chat-link";
    help.textContent = "💬 Need help? Chat with us";
    help.onclick = (e) => {
      e.preventDefault();
      launcher.style.display = "";
      openChat();
    };
    f.appendChild(help);
  });

  function performLogout() {
    // Clear local-only — server keeps the history for when this user signs back in
    localStorage.removeItem("voltmart_user");
    clearHistory();
    window.location = "index.html";
  }
  // expose for non-chatbot UI to call (e.g., login.html nav)
  window.voltmartLogout = performLogout;

  // Logged-in: welcome banner + nav swap (hide Sign in / Create account, add Sign out)
  const u = currentUser();
  if (u) {
    const banner = document.getElementById("welcome-banner");
    if (banner) {
      banner.innerHTML = `Welcome, <strong>${u.name}</strong>! 👋 Glad to have you back.`;
      banner.style.display = "block";
    }
    document.querySelectorAll(".nav").forEach(nav => {
      if (nav.querySelector(".nav-user")) return;

      // Hide Sign in / Create account links
      nav.querySelectorAll("a").forEach(a => {
        const href = (a.getAttribute("href") || "").toLowerCase();
        if (href.includes("login") || href.includes("signup")) {
          a.style.display = "none";
        }
      });

      // Add "Hi, name" chip (opens chatbot)
      const userChip = document.createElement("a");
      userChip.className = "nav-user";
      userChip.href = "#";
      userChip.textContent = `Hi, ${u.name}`;
      userChip.title = "Open assistant";
      userChip.onclick = (e) => { e.preventDefault(); openChat(); };
      nav.insertBefore(userChip, nav.firstChild);

      // Add "Sign out" link
      const signout = document.createElement("a");
      signout.className = "nav-signout";
      signout.href = "#";
      signout.textContent = "Sign out";
      signout.onclick = (e) => { e.preventDefault(); performLogout(); };
      nav.insertBefore(signout, userChip.nextSibling);
    });
  } else {
    // Not logged in: make sure Sign out link (if any leftover) is hidden
    document.querySelectorAll(".nav-signout, .nav-user").forEach(el => el.remove());
  }
})();
