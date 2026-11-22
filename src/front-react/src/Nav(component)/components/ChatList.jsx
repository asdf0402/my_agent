function ChatList({ chats, currentChatId, onSelectChat }) {   //recent-chat
    return (
        <section className="nav-section" aria-labelledby="recent-label">
            <h2 id="recent-label" className="nav-label">최근 대화</h2>

            {chats.length === 0 && <p className="nav-empty">아직 대화가 없어요</p>}

            {chats.map((chat) => (
                <button
                    key={chat.id}
                    className="nav-item"
                    type="button"
                    aria-current={chat.id === currentChatId ? "page" : undefined}
                    onClick={() => onSelectChat(chat.id)}
                >
                    <span className="nav-item-label">{chat.title}</span>
                </button>
            ))}
        </section>
    )
}

export default ChatList
