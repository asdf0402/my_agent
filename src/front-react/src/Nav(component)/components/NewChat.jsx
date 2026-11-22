import { PlusIcon } from "../../shared_component/icons"

// 새 채팅 화면일 때만(active) 포인트 색으로 강조
function NewChat({ collapsed = false, active, onClick }) {
    const class_name = active ? "new-chat active" : "new-chat"

    return (
        <button
            className={class_name}
            type="button"
            aria-label={collapsed ? "새 채팅" : undefined}
            aria-current={active ? "page" : undefined}
            onClick={onClick}
        >
            <PlusIcon size={18} strokeWidth={2} />
            {!collapsed && "새 채팅"}
        </button>
    )
}

export default NewChat
