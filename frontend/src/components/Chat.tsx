"use client";

import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import styles from "./Chat.module.css";

export default function Chat() {
  const [messages, setMessages] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const inputId = useId();
  const scrollerRef = useRef<HTMLDivElement>(null);

  // Keep the newest message in view after each send.
  useEffect(() => {
    const scroller = scrollerRef.current;
    if (scroller) {
      scroller.scrollTop = scroller.scrollHeight;
    }
  }, [messages]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text) {
      return;
    }
    setMessages((previous) => [...previous, text]);
    setDraft("");
  }

  return (
    <main className={styles.chat}>
      <h1 className={styles.heading}>Chatbot</h1>
      <div ref={scrollerRef} className={styles.messages}>
        {messages.length === 0 ? (
          <p className={styles.empty}>No messages yet.</p>
        ) : (
          <ol className={styles.list}>
            {messages.map((text, index) => (
              // Messages are only ever appended, so the index is a stable key.
              <li key={index} className={styles.message}>
                {text}
              </li>
            ))}
          </ol>
        )}
      </div>
      <form className={styles.composer} onSubmit={handleSubmit}>
        <label htmlFor={inputId} className={styles.label}>
          Message
        </label>
        <input
          id={inputId}
          type="text"
          autoComplete="off"
          className={styles.input}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
        <button type="submit" className={styles.button}>
          Send
        </button>
      </form>
    </main>
  );
}
