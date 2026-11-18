import './App.css'

import { useState } from "react"

import Chat from "./components/Chat"
import ChatInput from "./components/ChatInput"
import ChatList from "./components/ChatList"
import Config from "./components/Config"
import Dialog from "./components/Dialog"
import Header from "./components/Header"
import NewChat from "./components/NewChat"
import ProjectList from "./components/ProjectList"


function App() {
  return (
    <>
        <nav> {/*asdie*/}
            {/* 헤더 */}
            <Header />

            {/* <!-- 새 채팅 --> */}
            <NewChat />

            {/* <!-- 프로젝트 --> */}
            <ProjectList />

            {/* <!-- 프로젝트 만드는 폼 --> */}
            <Dialog />
            <hr />

            {/* <!-- 최근 대화 --> */}
            <ChatList />
            <hr />

            {/* <!-- 설정 --> */}
            <Config />
        </nav>

        <main>
            <section id="chat">
                <Chat />
            </section>
            <section id="input">
                <ChatInput />
            </section>
        </main>
    </>
  )
}

export default App