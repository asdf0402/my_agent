import { useState, useEffect } from "react"

import Chat from "./components/Chat"
import ChatInput from "./components/ChatInput"
import { SunIcon, SearchIcon } from "../shared_component/icons"

const SUGGESTIONS = ["웹에서 최신 정보 찾기", "개념 쉽게 설명받기", "단계별 계획 세우기"]

function Main({ messages, onMessages, projects, chats, onChatList, onProjectList, currentChatId, onCurrentChatId, currentProjectId , onProjectManaging}) {
    const current_messages = messages[currentChatId] ?? []
    const [draft, setDraft] = useState("")

    // 새 대화:   post("/chats")                    | post("/project/{project_id}/chat")
    // 기존 대화: post("/chat/{chat_id}/message")    | post("/project/{project_id}/{chat_id}/message")
    async function send() {
        const text = draft.trim()
        if (!text) return
        const user_message = { role: "user", content: text }
        const in_project = currentProjectId !== null

        if (currentChatId === null) {   // 새 대화 (일반 / 프로젝트)
            const url = in_project
                ? `http://localhost:8000/project/${currentProjectId}/chat`
                : `http://localhost:8000/chats`
            try {
                const res = await fetch(url, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ user_message: text })
                });
                if (!res.ok) throw new Error(`send error ${res.status}`);
                const data = await res.json()  // { chat_id, title, answer } (+ project_id)
                setDraft("")
                // 새 대화의 캐시를 질문 + 답변으로 만들고, 그 대화로 이동
                onMessages((prev) => ({
                    ...prev,
                    [data.chat_id]: [user_message, { role: "assistant", content: data.answer }],
                }))
                onCurrentChatId(data.chat_id)

                const new_chat = { chat_id: data.chat_id, title: data.title }
                if (in_project) {
                    // 해당 프로젝트의 chats 맨 앞에 추가
                    onProjectList((prev) => prev.map((project) =>
                        project.project_id === currentProjectId
                            ? { ...project, chats: [new_chat, ...project.chats] }
                            : project
                    ))
                } else {
                    onChatList((prev) => [new_chat, ...prev])
                }
            } catch (err) {
                console.error(err)
            }
        } else {    // 기존 대화 (일반 / 프로젝트)
            const url = in_project
                ? `http://localhost:8000/project/${currentProjectId}/${currentChatId}/message`
                : `http://localhost:8000/chat/${currentChatId}/message`
            try {
                const res = await fetch(url, {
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
    } //end of send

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

    //프로젝트 매니징 화면
    if (onProjectManaging !== null) {
        return (
            <main>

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
