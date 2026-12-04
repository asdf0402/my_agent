import { PlusIcon, FolderIcon, ChevronIcon, TrashIcon } from "../../shared_component/icons"

function ProjectList({ projects, currentChatId, currentProjectId, onSelectProjectChat, onAdd, onDelete }) {
    return (
        <section className="nav-section" aria-labelledby="project-label">
            <div className="nav-section-header">
                <h2 id="project-label" className="nav-label">프로젝트</h2>
                <button className="icon-btn add-btn" type="button" aria-label="프로젝트 추가" onClick={onAdd}>
                    <PlusIcon size={18} />
                </button>
            </div>

            {projects.length === 0 && <p className="nav-empty">아직 프로젝트가 없어요</p>}

            {projects.map((project) => (
                <details className="project" key={project.project_id}>
                    <summary className="nav-item nav-row">
                        <span className="chevron"><ChevronIcon size={16} /></span>
                        <FolderIcon size={18} />
                        <span className="nav-item-label">{project.project_name}</span>
                        <button
                            className="icon-btn delete-btn"
                            type="button"
                            aria-label={`${project.project_name} 삭제`}
                            onClick={(event) => {
                                // summary 안의 버튼이라, 막지 않으면 클릭할 때 프로젝트가 접혔다 펴짐
                                event.preventDefault()
                                event.stopPropagation()
                                onDelete(project.project_id)
                            }}
                        >
                            <TrashIcon size={16} />
                        </button>
                    </summary>
                    {/* 프로젝트 안에서 새 대화 시작 (chat_id = null) */}
                    <button
                        className="nav-item nav-sub"
                        type="button"
                        aria-current={
                            project.project_id === currentProjectId && currentChatId === null ? "page" : undefined
                        }
                        onClick={() => onSelectProjectChat(project.project_id, null)}
                    >
                        <PlusIcon size={16} />
                        <span className="nav-item-label">새 채팅</span>
                    </button>
                    {project.chats.map((chat) => (
                            <button
                                key={chat.chat_id}
                                className="nav-item nav-sub"
                                type="button"
                                aria-current={chat.chat_id === currentChatId ? "page" : undefined}
                                onClick={() => onSelectProjectChat(project.project_id, chat.chat_id)}
                            >
                                <span className="nav-item-label">{chat.title}</span>
                            </button>
                        ))}
                </details>
            ))}
        </section>
    )
}

export default ProjectList
