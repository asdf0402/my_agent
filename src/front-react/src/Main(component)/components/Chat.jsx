import { SunIcon } from "../../shared_component/icons"

function Chat({ messages }) {
    return (
        <div className="messages">
            {messages.map((message, index) =>
                message.role === "user" ? (
                    <div key={index} className="msg-user">{message.content}</div>
                ) : (
                    <div key={index} className="msg-assistant">
                        <div className="avatar"><SunIcon size={18} /></div>
                        <div className="msg-body">{message.content}</div>
                    </div>
                )
            )}
        </div>
    )
}

export default Chat
