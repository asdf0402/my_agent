import { PanelIcon } from "../../shared_component/icons"

function Header({ collapsed = false, onToggle }) {
    const label = collapsed ? "사이드바 펼치기" : "사이드바 접기"

    if (collapsed) {
        return (
            <button className="icon-btn" type="button" aria-label={label} aria-expanded="false" onClick={onToggle}>
                <PanelIcon />
            </button>
        )
    }

    return (
        <div className="sidebar-header">
            <span className="sidebar-title">나만의 에이전트</span>
            <button className="icon-btn" type="button" aria-label={label} aria-expanded="true" onClick={onToggle}>
                <PanelIcon />
            </button>
        </div>
    )
}

export default Header
