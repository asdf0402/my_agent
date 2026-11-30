import { useEffect, useRef } from "react"
import { CloseIcon } from "../../shared_component/icons"

// 프로젝트 생성창. nav 밖(App)에서 렌더링해서 사이드바를 접어도 영향을 받지 않는다.
function Dialog({ open, onClose, onCreate }) {
    const dialog_ref = useRef(null)
    const form_ref = useRef(null)
    const name_ref = useRef(null)

    useEffect(() => {
        const dialog = dialog_ref.current
        if (open && !dialog.open) {
            dialog.showModal()
            name_ref.current.focus()   // 열자마자 이름을 바로 입력할 수 있게
        }
        if (!open && dialog.open) dialog.close()
    }, [open])

    function handle_submit(event) {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        onCreate({
            name: data.get("projectName").trim(),
            description: data.get("projectDescription").trim(),
            guideline: data.get("projectGuideline").trim(),
        })
        form_ref.current.reset()
    }

    function handle_close() {
        form_ref.current.reset()
        onClose()
    }

    return (
        <dialog
            ref={dialog_ref}
            className="project-dialog"
            aria-labelledby="dialog-title"
            onClose={handle_close}   // Esc로 닫을 때
        >
            <div className="dialog-head">
                <div>
                    <h2 id="dialog-title">새 프로젝트</h2>
                    <p>대화를 주제별로 묶어서 관리할 수 있어요.</p>
                </div>
                <button className="icon-btn" type="button" aria-label="닫기" onClick={handle_close}>
                    <CloseIcon />
                </button>
            </div>

            <form ref={form_ref} className="project-form" onSubmit={handle_submit}>
                <div className="field">
                    <label htmlFor="project-name">프로젝트 이름</label>
                    <input ref={name_ref} id="project-name" name="projectName" required placeholder="예: 사회" />
                </div>
                <div className="field">
                    <label htmlFor="project-description">
                        설명 <span className="optional">(선택)</span>
                    </label>
                    <textarea
                        id="project-description"
                        name="projectDescription"
                        rows="3"
                        placeholder="이 프로젝트에서 다룰 내용을 적어 주세요"
                    />
                </div>
                <div className="field">
                    <label htmlFor="project-guideline">
                        지침 <span className="optional">(선택)</span>
                    </label>
                    <textarea
                        id="project-guideline"
                        name="projectGuideline"
                        rows="4"
                        placeholder="이 프로젝트에서 AI가 따를 규칙을 적어 주세요"
                    />
                </div>
                <div className="dialog-actions">
                    <button className="btn btn-secondary" type="button" onClick={handle_close}>취소</button>
                    <button className="btn btn-primary" type="submit">만들기</button>
                </div>
            </form>
        </dialog>
    )
}

export default Dialog
