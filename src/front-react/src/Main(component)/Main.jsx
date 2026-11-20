import Chat from "./components/Chat"
import ChatInput from "./components/ChatInput"

function Main() {
    return (
        <>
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

export default Main