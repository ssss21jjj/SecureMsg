# gui.py
import tkinter as tk
from tkinter import messagebox, scrolledtext
import threading
import time
import datetime

from client import MessageClient

# ── Colour palette ───────────────────────────────────────────────────────
BG      = "#1e1e2e"
PANEL   = "#2a2a3e"
ACCENT  = "#7c3aed"
ACCENT2 = "#a78bfa"
TEXT    = "#e2e8f0"
MUTED   = "#94a3b8"
OK      = "#22c55e"
ERR     = "#ef4444"
SENT    = "#3b3b5c"
RECV    = "#1a3a2a"

F_MAIN  = ("Segoe UI", 10)
F_BIG   = ("Segoe UI", 20, "bold")
F_HEAD  = ("Segoe UI", 13, "bold")
F_SM    = ("Segoe UI", 9)
F_MSG   = ("Segoe UI", 10)


class GUIApp:
    """
    Main Tkinter application.
    Switches between Login, Register, and Dashboard frames.
    Background thread auto-refreshes messages every 3 seconds.
    """

    def __init__(self):
        self.client = MessageClient()
        self.root = tk.Tk()
        self.root.title("SecureMsg — Encrypted Messaging")
        self.root.geometry("980x640")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self._frame = None
        self._stop_refresh = threading.Event()
        self._current_chat = None
        self._show_login()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self._stop_refresh.set()
        self.client.logout()
        self.root.destroy()

    # ── Frame helpers ─────────────────────────────────────────────────────

    def _clear_frame(self):
        self._stop_refresh.set()
        if self._frame:
            self._frame.destroy()
        self._frame = tk.Frame(self.root, bg=BG)
        self._frame.pack(fill="both", expand=True)
        return self._frame

    def _entry(self, parent, show="", width=32):
        var = tk.StringVar()
        ent = tk.Entry(
            parent, textvariable=var, width=width, font=F_MAIN,
            bg="#3a3a5e", fg=TEXT, insertbackground=TEXT,
            relief="flat", show=show
        )
        ent.pack(pady=(3, 12), ipady=7)
        return var, ent

    def _button(self, parent, text, cmd, primary=True, width=30):
        bg = ACCENT if primary else PANEL
        fg = "white" if primary else ACCENT2
        return tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, font=F_MAIN, width=width,
            relief="flat", pady=7, cursor="hand2",
            activebackground=ACCENT2
        )

    # ── Login ─────────────────────────────────────────────────────────────

    def _show_login(self):
        self._current_chat = None
        frame = self._clear_frame()

        card = tk.Frame(frame, bg=PANEL, padx=50, pady=40)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="🔐 SecureMsg", font=F_BIG, fg=ACCENT2, bg=PANEL).pack(pady=(0, 4))
        tk.Label(card, text="End-to-End Encrypted Messaging", font=F_SM, fg=MUTED, bg=PANEL).pack(pady=(0, 25))

        tk.Label(card, text="Username", font=F_MAIN, fg=TEXT, bg=PANEL).pack(anchor="w")
        u_var, u_ent = self._entry(card)

        tk.Label(card, text="Password", font=F_MAIN, fg=TEXT, bg=PANEL).pack(anchor="w")
        p_var, p_ent = self._entry(card, show="●")

        status = tk.Label(card, text="", font=F_SM, fg=ERR, bg=PANEL)
        status.pack(pady=(0, 8))

        def do_login(event=None):
            u, p = u_var.get().strip(), p_var.get()
            if not u or not p:
                status.config(text="Please fill in all fields.", fg=ERR)
                return
            status.config(text="Connecting…", fg=MUTED)
            frame.update_idletasks()
            resp = self.client.login(u, p)
            if resp.get("status") == "success":
                self._show_dashboard()
            else:
                status.config(text=resp.get("message", "Login failed"), fg=ERR)

        u_ent.bind("<Return>", do_login)
        p_ent.bind("<Return>", do_login)

        self._button(card, "Login", do_login).pack(pady=3)
        tk.Label(card, text="No account yet?", font=F_SM, fg=MUTED, bg=PANEL).pack(pady=(14, 0))
        self._button(card, "Register here →", self._show_register, primary=False).pack()
        u_ent.focus()

    # ── Register ──────────────────────────────────────────────────────────

    def _show_register(self):
        frame = self._clear_frame()

        card = tk.Frame(frame, bg=PANEL, padx=50, pady=40)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="📝 Create Account", font=F_HEAD, fg=ACCENT2, bg=PANEL).pack(pady=(0, 22))

        tk.Label(card, text="Username", font=F_MAIN, fg=TEXT, bg=PANEL).pack(anchor="w")
        u_var, _ = self._entry(card)

        tk.Label(card, text="Password", font=F_MAIN, fg=TEXT, bg=PANEL).pack(anchor="w")
        p_var, _ = self._entry(card, show="●")

        tk.Label(card, text="Confirm Password", font=F_MAIN, fg=TEXT, bg=PANEL).pack(anchor="w")
        c_var, _ = self._entry(card, show="●")

        status = tk.Label(card, text="", font=F_SM, fg=ERR, bg=PANEL)
        status.pack(pady=(0, 8))

        def do_register():
            u, p, c = u_var.get().strip(), p_var.get(), c_var.get()
            if not u or not p:
                status.config(text="Fill in all fields.", fg=ERR)
                return
            if p != c:
                status.config(text="Passwords do not match.", fg=ERR)
                return
            if len(p) < 6:
                status.config(text="Password must be at least 6 characters.", fg=ERR)
                return
            resp = self.client.register(u, p)
            if resp.get("status") == "success":
                status.config(text="✔ Account created! Redirecting…", fg=OK)
                frame.after(1300, self._show_login)
            else:
                status.config(text=resp.get("message", "Error"), fg=ERR)

        self._button(card, "Create Account", do_register).pack(pady=3)
        self._button(card, "← Back to Login", self._show_login, primary=False).pack(pady=(10, 0))

    # ── Dashboard ─────────────────────────────────────────────────────────

    def _show_dashboard(self):
        self._stop_refresh.clear()
        frame = self._clear_frame()

        # ── Sidebar ──────────────────────────────────────────────────────
        sidebar = tk.Frame(frame, bg=PANEL, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="SecureMsg", font=("Segoe UI", 13, "bold"),
                 fg=ACCENT2, bg=PANEL).pack(pady=(20, 4))
        tk.Label(sidebar, text=f"👤 {self.client.username}", font=F_SM,
                 fg=OK, bg=PANEL).pack(pady=(0, 16))

        tk.Label(sidebar, text="Users", font=F_SM, fg=MUTED, bg=PANEL).pack(anchor="w", padx=12)

        user_frame = tk.Frame(sidebar, bg=PANEL)
        user_frame.pack(fill="both", expand=True, padx=8, pady=4)

        user_listbox = tk.Listbox(
            user_frame, bg="#1e1e2e", fg=TEXT, font=F_MAIN,
            selectbackground=ACCENT, selectforeground="white",
            relief="flat", borderwidth=0, activestyle="none"
        )
        user_listbox.pack(fill="both", expand=True)

        tk.Button(sidebar, text="🔄 Refresh Users",
                  command=lambda: self._load_users(user_listbox),
                  bg=PANEL, fg=MUTED, font=F_SM, relief="flat",
                  cursor="hand2").pack(pady=4)

        tk.Button(sidebar, text="Logout",
                  command=self._logout,
                  bg="#3a1a1a", fg=ERR, font=F_SM,
                  relief="flat", cursor="hand2").pack(pady=(4, 16))

        # ── Main chat area ────────────────────────────────────────────────
        main = tk.Frame(frame, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        # Header
        self._chat_header = tk.Label(main, text="← Select a user to start chatting",
                                     font=F_HEAD, fg=MUTED, bg=BG, anchor="w")
        self._chat_header.pack(fill="x", padx=16, pady=(14, 4))

        # Status bar
        self._status_bar = tk.Label(main, text="🔒 All messages encrypted in transit and at rest",
                                    font=F_SM, fg=OK, bg=BG, anchor="w")
        self._status_bar.pack(fill="x", padx=16)

        tk.Frame(main, bg="#3a3a5e", height=1).pack(fill="x", padx=16, pady=6)

        # Message display
        self._msg_display = scrolledtext.ScrolledText(
            main, bg=BG, fg=TEXT, font=F_MSG, relief="flat",
            state="disabled", wrap="word", padx=10, pady=8
        )
        self._msg_display.pack(fill="both", expand=True, padx=16)
        self._msg_display.tag_config("sent",  background=SENT,  foreground=TEXT,
                                     lmargin1=80, lmargin2=80, rmargin=10, spacing3=4)
        self._msg_display.tag_config("recv",  background=RECV,  foreground=TEXT,
                                     lmargin1=10, lmargin2=10, rmargin=80, spacing3=4)
        self._msg_display.tag_config("info",  foreground=MUTED, justify="center", spacing3=4)
        self._msg_display.tag_config("time",  foreground=MUTED, font=("Segoe UI", 8))

        # Input area
        input_frame = tk.Frame(main, bg=PANEL, pady=10)
        input_frame.pack(fill="x", padx=16, pady=10)

        self._msg_input = tk.Entry(input_frame, font=F_MAIN, bg="#3a3a5e",
                                   fg=TEXT, insertbackground=TEXT, relief="flat")
        self._msg_input.pack(side="left", fill="x", expand=True, ipady=8, padx=(10, 8))
        self._msg_input.bind("<Return>", lambda e: self._send_message())

        tk.Button(input_frame, text="Send ➤", command=self._send_message,
                  bg=ACCENT, fg="white", font=F_MAIN, relief="flat",
                  padx=16, pady=6, cursor="hand2").pack(side="left", padx=(0, 10))

        # Logs section
        tk.Label(main, text="Server Log", font=F_SM, fg=MUTED, bg=BG, anchor="w").pack(
            fill="x", padx=16, pady=(4, 0))
        self._log_box = scrolledtext.ScrolledText(
            main, bg="#111122", fg=MUTED, font=("Consolas", 8),
            height=5, relief="flat", state="disabled"
        )
        self._log_box.pack(fill="x", padx=16, pady=(0, 10))

        def on_user_select(event):
            sel = user_listbox.curselection()
            if not sel:
                return
            chosen = user_listbox.get(sel[0])
            if chosen == self.client.username:
                return
            self._current_chat = chosen
            self._chat_header.config(
                text=f"💬 Chat with {chosen}  🔒 E2E Encrypted", fg=TEXT
            )
            self._refresh_messages()

        user_listbox.bind("<<ListboxSelect>>", on_user_select)

        # Load users and start auto-refresh
        self._load_users(user_listbox)
        self._start_auto_refresh()

    # ── Dashboard helpers ─────────────────────────────────────────────────

    def _load_users(self, listbox):
        resp = self.client.get_users()
        if resp.get("status") == "success":
            listbox.delete(0, tk.END)
            for u in resp["users"]:
                marker = " ✔" if u == self.client.username else ""
                listbox.insert(tk.END, f"{u}{marker}")

    def _send_message(self):
        if not self._current_chat:
            messagebox.showwarning("No User", "Please select a user to message.")
            return
        content = self._msg_input.get().strip()
        if not content:
            return
        self._msg_input.delete(0, tk.END)
        resp = self.client.send_message(self._current_chat, content)
        if resp.get("status") == "success":
            self._log(f"Sent to {self._current_chat}")
            self._refresh_messages()
        else:
            self._log(f"Send failed: {resp.get('message')}", error=True)

    def _refresh_messages(self):
        if not self._current_chat:
            return
        resp = self.client.get_messages()
        if resp.get("status") != "success":
            return
        messages = resp.get("messages", [])
        # Filter to only messages between current user and selected chat
        conversation = [
            m for m in messages
            if (m["sender"] == self.client.username and m["recipient"] == self._current_chat)
            or (m["sender"] == self._current_chat and m["recipient"] == self.client.username)
        ]
        self._msg_display.config(state="normal")
        self._msg_display.delete("1.0", tk.END)
        if not conversation:
            self._msg_display.insert(tk.END, "No messages yet. Say hello! 👋\n", "info")
        for msg in conversation:
            ts = datetime.datetime.fromtimestamp(msg["timestamp"]).strftime("%H:%M")
            is_sent = msg["sender"] == self.client.username
            tag = "sent" if is_sent else "recv"
            prefix = f"You [{ts}]" if is_sent else f"{msg['sender']} [{ts}]"
            self._msg_display.insert(tk.END, f"  {prefix}\n", "time")
            self._msg_display.insert(tk.END, f"  {msg['content']}\n\n", tag)
        self._msg_display.config(state="disabled")
        self._msg_display.see(tk.END)

    def _log(self, msg, error=False):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        colour = "#ef4444" if error else "#94a3b8"
        self._log_box.config(state="normal")
        self._log_box.insert(tk.END, f"[{ts}] {msg}\n")
        self._log_box.config(state="disabled")
        self._log_box.see(tk.END)

    def _start_auto_refresh(self):
        def loop():
            while not self._stop_refresh.is_set():
                if self._current_chat:
                    self.root.after(0, self._refresh_messages)
                time.sleep(3)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def _logout(self):
        self._stop_refresh.set()
        self.client.logout()
        self._show_login()
