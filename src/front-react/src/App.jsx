import './App.css'

import { useState, useEffect } from "react"

import Nav from "./Nav(component)/Nav"
import Main from "./Main(component)/Main"
import Dialog from "./Nav(component)/components/Dialog"



function App() {
  const [project_list, setProjectList] = useState([])   // { id, name, description }
  const [chat_list, setChatList] = useState([])         // { id, project_id, title }
  const [current_chat_id, setCurrentChatId] = useState(null)  // null이면 새 채팅 화면
  const [messages, setMessages] = useState([])          // { role: 'user' | 'assistant', content }
  // 좁은 화면에서는 사이드바가 본문을 덮지 않도록 접힌 상태로 시작
  const [sidebar_collapsed, setSidebarCollapsed] = useState(
    () => window.matchMedia("(max-width: 720px)").matches
  )
  const [dialog_open, setDialogOpen] = useState(false)

  function get_project_list() {
    try {
      const res = fetch("http://localhost:8000");
      if (!res.ok) throw new Error(`get project list error (${res.status})`)
    } catch (err) {
      
    }
  }

  function get_chat_list() {

  }

  useEffect(() => {
  async function load() {
    await get_project_list();
    await get_chat_list();
  }

  load();
}, []);

  function start_new_chat() {
    setCurrentChatId(null)
    setMessages([])
  }

  function select_chat(chat_id) {
    setCurrentChatId(chat_id)
    setMessages([])   // TODO: GET /chat/{chat_id} 로 메시지 불러오기
  }

  function send_message(text) {
    // TODO: POST /chats, POST /chat/{chat_id}/message 연결
    // 지금은 화면 확인용으로 내 메시지만 바로 보여 준다.
    if (current_chat_id === null) {
      const new_chat = { id: crypto.randomUUID(), project_id: null, title: text.slice(0, 30) }
      setChatList((prev) => [new_chat, ...prev])
      setCurrentChatId(new_chat.id)
    }
    setMessages((prev) => [...prev, { role: 'user', content: text }])
  }

  function create_project(form) {
    // TODO: POST /project 연결
    setProjectList((prev) => [...prev, { id: crypto.randomUUID(), ...form }])
    setDialogOpen(false)
  }

  const current_chat = chat_list.find((chat) => chat.id === current_chat_id)

  return (
    <>
        <Nav
          collapsed={sidebar_collapsed}
          onToggle={() => setSidebarCollapsed((prev) => !prev)}
          isNewChat={current_chat_id === null}
          onNewChat={start_new_chat}
          projects={project_list}
          chats={chat_list}
          currentChatId={current_chat_id}
          onSelectChat={select_chat}
          onAddProject={() => setDialogOpen(true)}
        />
        <Main
          chatTitle={current_chat?.title}
          isNewChat={current_chat_id === null}
          messages={messages}
          onSend={send_message}
        />
        <Dialog
          open={dialog_open}
          onClose={() => setDialogOpen(false)}
          onCreate={create_project}
        />
    </>
  )
}
export default App
