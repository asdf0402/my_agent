import Header from "./components/Header"
import NewChat from "./components/NewChat"
import ProjectList from "./components/ProjectList"
import Dialog from "./components/Dialog"
import ChatList from "./components/ChatList"
import Setting from "./components/Setting"


function Nav() {
    return (
        <>
            <nav> {/*asdie*/}
                {/* 헤더 */}
                <Header />
    
                {/* <!-- 새 채팅 --> */}
                <NewChat />
    
                {/* <!-- 프로젝트 --> */}
                <ProjectList />
    
                {/* <!-- 프로젝트 만드는 폼 --> */}
                <Dialog />
    
                {/* <!-- 최근 대화 --> */}
                <ChatList />
    
                {/* <!-- 설정 --> */}
                <Setting />
            </nav>
        </>
    )
}

export default Nav
