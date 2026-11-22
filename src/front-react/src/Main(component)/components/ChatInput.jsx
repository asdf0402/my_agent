import { SendIcon } from "../../shared_component/icons"

function ChatInput({ value, onChange, onSubmit, placeholder = "메시지를 입력하세요", rows = 1 }) {
    function handle_submit(event) {
        event.preventDefault()
        onSubmit()
    }

    function handle_key_down(event) {
        // Enter는 보내기, Shift + Enter는 줄바꿈 (한글 조합 중에는 무시)
        if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault()
            onSubmit()
        }
    }

    return (
        <form className="composer" onSubmit={handle_submit}>
            <label htmlFor="user-question" className="sr-only">메시지</label>
            <textarea
                id="user-question"
                rows={rows}
                placeholder={placeholder}
                value={value}
                onChange={(event) => onChange(event.target.value)}
                onKeyDown={handle_key_down}
            />
            <button className="send-btn" type="submit" aria-label="보내기" disabled={!value.trim()}>
                <SendIcon />
            </button>
        </form>
    )
}

export default ChatInput
