// 선(stroke) 아이콘 모음. 색은 currentColor를 따른다.
function Svg({ size = 20, strokeWidth = 1.8, children }) {
    return (
        <svg
            width={size}
            height={size}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
        >
            {children}
        </svg>
    )
}

export function PanelIcon(props) {
    return <Svg {...props}><rect x="3" y="4" width="18" height="16" rx="3" /><path d="M9 4v16" /></Svg>
}

export function PlusIcon(props) {
    return <Svg {...props}><path d="M12 5v14M5 12h14" /></Svg>
}

export function FolderIcon(props) {
    return <Svg {...props}><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /></Svg>
}

export function ChevronIcon(props) {
    return <Svg {...props}><path d="M9 6l6 6-6 6" /></Svg>
}

export function ChatIcon(props) {
    return <Svg {...props}><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /></Svg>
}

export function SettingIcon(props) {
    return (
        <Svg {...props}>
            <path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12" />
            <circle cx="16" cy="6" r="2" />
            <circle cx="10" cy="12" r="2" />
            <circle cx="18" cy="18" r="2" />
        </Svg>
    )
}

export function SendIcon(props) {
    return <Svg strokeWidth={2} {...props}><path d="M12 19V5M5 12l7-7 7 7" /></Svg>
}

export function SunIcon(props) {
    return (
        <Svg {...props}>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </Svg>
    )
}

export function SearchIcon(props) {
    return <Svg {...props}><circle cx="11" cy="11" r="7" /><path d="M20 20l-3.5-3.5" /></Svg>
}

export function CloseIcon(props) {
    return <Svg {...props}><path d="M6 6l12 12M18 6L6 18" /></Svg>
}

export function TrashIcon(props) {
    return <Svg {...props}><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" /></Svg>
}
