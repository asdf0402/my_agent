import { useState } from "react"

import Chat from "./components/Chat"
import ChatInput from "./components/ChatInput"
import { SunIcon, SearchIcon } from "../shared_component/icons"

const SUGGESTIONS = ["웹에서 최신 정보 찾기", "개념 쉽게 설명받기", "단계별 계획 세우기"]

function Main({ chatTitle, isNewChat, messages, onSend }) {
    const [draft, setDraft] = useState("")

    function send() {
        const text = draft.trim()
        if (!text) return
        onSend(text)
        setDraft("")
    }

    // 새 채팅 화면
    if (isNewChat) {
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
            <header className="chat-header">
                <h1>{chatTitle}</h1>
            </header>
            <section className="chat-scroll" aria-label="대화 내용">
                <Chat messages={messages} />
            </section>
            <div className="composer-wrap">
                <ChatInput value={draft} onChange={setDraft} onSubmit={send} />
                <p className="composer-hint">Enter로 보내기 · Shift + Enter로 줄바꿈</p>
            </div>
        </main>
    )
}

export default Main
