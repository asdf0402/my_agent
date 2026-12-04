import Header from "./components/Header"
import NewChat from "./components/NewChat"
import ProjectList from "./components/ProjectList"
import ChatList from "./components/ChatList"
import Setting from "./components/Setting"
import { FolderIcon, ChatIcon } from "../shared_component/icons"


function Nav({
    collapsed,
    onToggle,
    projects,
    chats,
    currentChatId,
    currentProjectId,
    onSelectChat,
    onSelectProjectChat,
    onDeleteChat,
    onDeleteProject,
    onAddProject,
}) {
    // 접힌 사이드바: 아이콘만 표시
    if (collapsed) {
        return (
            <nav className="sidebar collapsed" aria-label="사이드바">
                <Header collapsed onToggle={onToggle} />
                <NewChat collapsed active={currentChatId === null && currentProjectId === null} onClick={() => onSelectChat(null)} />
                <hr className="divider" />
                <button className="icon-btn" type="button" aria-label="프로젝트" onClick={onToggle}>
                    <FolderIcon />
                </button>
                <button className="icon-btn" type="button" aria-label="최근 대화" onClick={onToggle}>
                    <ChatIcon />
                </button>
                <Setting collapsed />
            </nav>
        )
    }

    return (
        <nav className="sidebar" aria-label="사이드바">
            {/* 헤더 */}
            <Header onToggle={onToggle} />

            {/* 새 채팅 */}
            <NewChat active={currentChatId === null && currentProjectId === null} onClick={() => onSelectChat(null)} />
            <hr className="divider" />

            {/* 프로젝트 */}
            <ProjectList
                projects={projects}
                currentChatId={currentChatId}
                currentProjectId={currentProjectId}
                onSelectProjectChat={onSelectProjectChat}
                onAdd={onAddProject}
                onDelete={onDeleteProject}
            />
            <hr className="divider" />

            {/* 최근 대화 */}
            <ChatList
                chats={chats}
                currentChatId={currentChatId}
                onSelectChat={onSelectChat}
                onDeleteChat={onDeleteChat}
            />

            {/* 설정 */}
            <Setting />
        </nav>
    )
}

export default Nav
