import './App.css'

import { useState, useEffect } from "react"

import Nav from "./Nav(component)/Nav"
import Main from "./Main(component)/Main"
import Dialog from "./Nav(component)/components/Dialog"



function App() {
  const [project_list, setProjectList] = useState([])   // { project_id, project_name, project_description, updated_at, chats}
  const [chat_list, setChatList] = useState([])         // { id, title, updated_at }
  const [current_chat_id, setCurrentChatId] = useState(null)  // null이면 새 채팅 화면
  const [current_project_id, setCurrentProjectId] = useState(null)
  const [messages, setMessages] = useState({})          // { chat_id: [{ role, content }, ...] }
  const [project_managing, setProjectManaging] = useState(null);  //추가 예정
  // 좁은 화면에서는 사이드바가 본문을 덮지 않도록 접힌 상태로 시작
  const [sidebar_collapsed, setSidebarCollapsed] = useState(
    () => window.matchMedia("(max-width: 720px)").matches
  )
  const [dialog_open, setDialogOpen] = useState(false)

  //get("/projects")
  async function get_project_list() {
    try {
      const res = await fetch("http://localhost:8000/projects");
      if (!res.ok) throw new Error(`get project list error (${res.status})`)
      const project_list = await res.json()
      
      setProjectList(project_list)
    } catch (err) {
      console.error(err);
    }
  }

  //get("/chats")
  async function get_chat_list() {
    try {
      const res = await fetch("http://localhost:8000/chats")
    if (!res.ok) throw new Error(`get chat list error(${res.status})`);
    const chat_list = await res.json()

    setChatList(chat_list)
    } catch (err) {
      console.error(err);
    }
  }

  useEffect(() => {
  async function load() {
    await get_project_list();
    await get_chat_list();
  }
  load();
}, []);

  // get("/chat/{chat_id}")
  async function handleSelectChat(chat_id) {
    setCurrentProjectId(null)
    setCurrentChatId(chat_id)
    if (chat_id === null || chat_id in messages) return   // 새 채팅이거나 이미 불러온 대화

    try {
      const res = await fetch(`http://localhost:8000/chat/${chat_id}`)
      if (!res.ok) throw new Error(`get chat message error ${res.status}`)
      const data = await res.json()  // { chat_id, messages: [...] }
      setMessages((prev) => ({ ...prev, [chat_id]: data.messages }))
    } catch (err) {
      console.error(err)
    }
  }

  // delete("/chat/{chat_id}")
  async function delete_chat(chat_id) {
    if (!window.confirm("이 대화를 삭제할까요?")) return

    try {
      const res = await fetch(`http://localhost:8000/chat/${chat_id}`, { method: "DELETE" })
      if (!res.ok) throw new Error(`delete chat error ${res.status}`)

      // 사이드바 목록에서 빼기
      setChatList((prev) => prev.filter((chat) => chat.chat_id !== chat_id))
      // 메시지 캐시에서 빼기
      setMessages((prev) => {
        const next = { ...prev }
        delete next[chat_id]
        return next
      })
      // 보고 있던 대화를 지웠으면 새 채팅 화면으로
      if (current_chat_id === chat_id) setCurrentChatId(null)
    } catch (err) {
      console.error(err)
    }
  }

  //--------------project 관련------------------
  //post("/project")
  async function create_project({ name, description, guideline }) {
    try {
      const res = await fetch("http://localhost:8000/project", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_name: name,
          project_description: description,
          project_guideline: guideline,
        }),
      })
      if (!res.ok) throw new Error(`create project error (${res.status})`)
      const project = await res.json()   // { project_id, project_name, project_description, project_guideline }

      // 응답에 chats가 없으므로 빈 배열을 붙여서 목록 맨 앞에 추가
      setProjectList((prev) => [{ ...project, chats: [] }, ...prev])
      setDialogOpen(false)
    } catch (err) {
      console.error(err)
    }
  }

  //get("/project/{project_id}")
  async function handleSelectProjectChat(project_id, chat_id) {
    setCurrentProjectId(project_id)
    setCurrentChatId(chat_id)
    if (chat_id === null || chat_id in messages) return   // 새 채팅이거나 이미 불러온 대화

    try {
      const res = await fetch(`http://localhost:8000/project/${project_id}`)
      if (!res.ok) throw new Error(`get project messages error ${res.status}`)
      const rows = await res.json()   // [{ chat_id, id, role, content, created_at }, ...]

      // 프로젝트 안 모든 대화의 메시지가 섞여 오므로 chat_id별로 묶기
      const grouped = {}
      for (const row of rows) {
        if (!grouped[row.chat_id]) grouped[row.chat_id] = []
        grouped[row.chat_id].push(row)
      }
      setMessages((prev) => ({ ...prev, ...grouped }))
    } catch (err) {
      console.error(err)
    }
  } //end of handleSelectProjectChat

  // delete("/project/{project_id}")
  async function delete_project(project_id) {
    if (!window.confirm("이 프로젝트와 안의 대화를 모두 삭제할까요?")) return

    try {
      const res = await fetch(`http://localhost:8000/project/${project_id}`, { method: "DELETE" })
      if (!res.ok) throw new Error(`delete project error ${res.status}`)

      // 지우기 전에 이 프로젝트에 있던 대화 id를 모아둠 (메시지 캐시 정리용)
      const project = project_list.find((p) => p.project_id === project_id)
      const chat_ids = project ? project.chats.map((chat) => chat.chat_id) : []

      // 사이드바 목록에서 빼기
      setProjectList((prev) => prev.filter((p) => p.project_id !== project_id))
      // 메시지 캐시에서 그 대화들 빼기
      setMessages((prev) => {
        const next = { ...prev }
        for (const chat_id of chat_ids) delete next[chat_id]
        return next
      })
      // 보고 있던 프로젝트를 지웠으면 새 채팅 화면으로
      if (current_project_id === project_id) {
        setCurrentProjectId(null)
        setCurrentChatId(null)
      }
    } catch (err) {
      console.error(err)
    }
  }

  //get("/project/manage") 추가 예정
  async function handleSelectProject(project_id) {
    setProjectManaging(true)
    setCurrentProjectId(project_id)
  }
  
  return (
    <>
        <Nav
          collapsed={sidebar_collapsed}
          onToggle={() => setSidebarCollapsed((prev) => !prev)}
          projects={project_list}
          chats={chat_list}
          currentChatId={current_chat_id}
          currentProjectId={current_project_id}
          onSelectChat={handleSelectChat}
          onSelectProjectChat={handleSelectProjectChat}
          onDeleteChat={delete_chat}
          onDeleteProject={delete_project}
          onAddProject={() => setDialogOpen(true)}
        />
        <Main
          messages={messages}
          onMessages={setMessages}
          projects={project_list}
          chats={chat_list}
          onChatList={setChatList}
          onProjectList={setProjectList}
          currentChatId={current_chat_id}
          onCurrentChatId={setCurrentChatId}
          currentProjectId={current_project_id}
          onProjectManaging={project_managing}
        />
        <Dialog
          open={dialog_open}
          onClose={() => setDialogOpen(false)}
          onCreate={create_project}
        />
        {/* <Setting /> */}
    </>
  )
}
export default App
