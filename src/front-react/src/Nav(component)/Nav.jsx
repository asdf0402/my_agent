import Header from "./components/Header"
import NewChat from "./components/NewChat"
import ProjectList from "./components/ProjectList"
import ChatList from "./components/ChatList"
import Setting from "./components/Setting"
import { FolderIcon, ChatIcon } from "../shared_component/icons"


function Nav({
    collapsed,
    onToggle,
    isNewChat,
    onNewChat,
    projects,
    chats,
    currentChatId,
    onSelectChat,
    onAddProject,
}) {
    // 접힌 사이드바: 아이콘만 표시
    if (collapsed) {
        return (
            <nav className="sidebar collapsed" aria-label="사이드바">
                <Header collapsed onToggle={onToggle} />
                <NewChat collapsed active={isNewChat} onClick={onNewChat} />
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

    // 프로젝트에 속하지 않은 대화만 최근 대화에 표시
    const recent_chats = chats.filter((chat) => !chat.project_id)

    return (
        <nav className="sidebar" aria-label="사이드바">
            {/* 헤더 */}
            <Header onToggle={onToggle} />

            {/* 새 채팅 */}
            <NewChat active={isNewChat} onClick={onNewChat} />
            <hr className="divider" />

            {/* 프로젝트 */}
            <ProjectList
                projects={projects}
                chats={chats}
                currentChatId={currentChatId}
                onSelectChat={onSelectChat}
                onAdd={onAddProject}
            />
            <hr className="divider" />

            {/* 최근 대화 */}
            <ChatList
                chats={recent_chats}
                currentChatId={currentChatId}
                onSelectChat={onSelectChat}
            />

            {/* 설정 */}
            <Setting />
        </nav>
    )
}

export default Nav
