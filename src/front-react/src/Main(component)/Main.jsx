import { useState, useEffect } from "react"

import Chat from "./components/Chat"
import ChatInput from "./components/ChatInput"
import { SunIcon, SearchIcon } from "../shared_component/icons"

const SUGGESTIONS = ["웹에서 최신 정보 찾기", "개념 쉽게 설명받기", "단계별 계획 세우기"]

function Main({ messages, onMessages,projects, chats, onChatList, currentChatId, onCurrentChatId }) {
    const current_messages = messages[currentChatId] ?? []
    const [draft, setDraft] = useState("")

    // post("/chats") & post("/chat/{chat_id}/message")
    async function send() {
        const text = draft.trim()
        if (!text) return
        const user_message = { role: "user", content: text }

        if (currentChatId === null) {
            try {
                const res = await fetch(`http://localhost:8000/chats`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ user_message: text })
                });
                if (!res.ok) throw new Error(`send error ${res.status}`);
                const data = await res.json()  // { chat_id, title, answer }
                setDraft("")
                onMessages((prev) => ({ // 새 대화의 캐시를 질문 + 답변으로 만들고, 그 대화로 이동
                    ...prev,
                    [data.chat_id]: [user_message, { role: "assistant", content: data.answer }],
                }))
                onCurrentChatId(data.chat_id)
                onChatList((prev) => [{ chat_id: data.chat_id, title: data.title }, ...prev])
            } catch (err) {
                console.error(err)
            }
        } else {
            try {
                const res = await fetch(`http://localhost:8000/chat/${currentChatId}/message`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ user_message: text })
                });
                if (!res.ok) throw new Error(`send error ${res.status}`);
                const data = await res.json()  // { chat_id, answer }
                setDraft("")
                // 기존 대화 캐시 뒤에 질문 + 답변 추가
                onMessages((prev) => ({
                    ...prev,
                    [currentChatId]: [
                        ...(prev[currentChatId] ?? []),
                        user_message,
                        { role: "assistant", content: data.answer },
                    ],
                }))
            } catch (err) {
                console.error(err)
            }
        }
    }
    // 새 채팅 화면
    if (currentChatId === null) {
        return (
            <main>
                <section className="empty-state">
                    <div className="empty-avatar"><SunIcon size={28} strokeWidth={1.6} /></div>
                    <h1 className="empty-title">무엇을 도와드릴까요?</h1>
                    <ChatInput
                        value={draft}
                        onChange={setDraft}
                        onSubmit={send}
                        placeholder="궁금한 것을 물어보세요"
                        rows={2}
                    />
                    <div className="chips">
                        {SUGGESTIONS.map((text, index) => (
                            <button key={text} className="chip" type="button" onClick={() => setDraft(text)}>
                                {index === 0 && <SearchIcon size={16} />}
                                {text}
                            </button>
                        ))}
                    </div>
                </section>
            </main>
        )
    }

    // 대화 화면
    return (
        <main>
            <section className="chat-scroll" aria-label="대화 내용">
                <Chat messages={current_messages} />
            </section>
            <div className="composer-wrap">
                <ChatInput value={draft} onChange={setDraft} onSubmit={send} />
                <p className="composer-hint">Enter로 보내기 · Shift + Enter로 줄바꿈</p>
            </div>
        </main>
    )
}

export default Main
