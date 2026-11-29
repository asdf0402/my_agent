import { TrashIcon } from "../../shared_component/icons"

function ChatList({ chats, currentChatId, onSelectChat, onDeleteChat }) {   //recent-chat
    return (
        <section className="nav-section" aria-labelledby="recent-label">
            <h2 id="recent-label" className="nav-label">최근 대화</h2>

            {chats.length === 0 && <p className="nav-empty">아직 대화가 없어요</p>}

            {chats.map((chat) => (
                <div key={chat.chat_id} className="nav-row">
                    <button
                        className="nav-item"
                        type="button"
                        aria-current={chat.chat_id === currentChatId ? "page" : undefined}
                        onClick={() => onSelectChat(chat.chat_id)}
                    >
                        <span className="nav-item-label">{chat.title}</span>
                    </button>
                    <button
                        className="icon-btn delete-btn"
                        type="button"
                        aria-label={`${chat.title} 삭제`}
                        onClick={() => onDeleteChat(chat.chat_id)}
                    >
                        <TrashIcon size={16} />
                    </button>
                </div>
            ))}
        </section>
    )
}

export default ChatList
