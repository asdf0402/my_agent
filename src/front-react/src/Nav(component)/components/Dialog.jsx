function Dialog() {
    return (
        <>
            <dialog id="project-dialog">   
                <form id="project-form">
                    <label for="project-name">프로젝트 이름</label>
                    <input id="project-name" name="projectName" required />
                    <label for="project-description">프로젝트 설명</label>
                    <input id="project-description" name="projectDescription" />
                    <button type="submit">생성</button>
                    <button id="cancel-project" type="button">취소</button>
                </form>
            </dialog>
            <hr></hr>
        </>
    )
}

export default Dialog