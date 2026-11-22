import { PlusIcon, FolderIcon, ChevronIcon } from "../../shared_component/icons"

function ProjectList({ projects, chats, currentChatId, onSelectChat, onAdd }) {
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
                <details className="project" key={project.id}>
                    <summary className="nav-item">
                        <span className="chevron"><ChevronIcon size={16} /></span>
                        <FolderIcon size={18} />
                        <span className="nav-item-label">{project.name}</span>
                    </summary>
                    {chats
                        .filter((chat) => chat.project_id === project.id)
                        .map((chat) => (
                            <button
                                key={chat.id}
                                className="nav-item nav-sub"
                                type="button"
                                aria-current={chat.id === currentChatId ? "page" : undefined}
                                onClick={() => onSelectChat(chat.id)}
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
