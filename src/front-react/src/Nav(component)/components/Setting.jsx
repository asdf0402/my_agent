import { SettingIcon } from "../../shared_component/icons"

function Setting({ collapsed = false }) {
    return (
        <div className="sidebar-footer">
            {collapsed ? (
                <button className="icon-btn" type="button" aria-label="설정">
                    <SettingIcon />
                </button>
            ) : (
                <button className="nav-item" type="button">
                    <SettingIcon size={18} />
                    설정
                </button>
            )}
        </div>
    )
}

export default Setting
