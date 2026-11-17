//사이드 바 토글
const btn_sidebar_toggle = document.querySelector("#sidebar-toggle")

btn_sidebar_toggle.addEventListener("click", () => {
    const collapsed = document.body.classList.toggle("sidebar-collapsed")

    btn_sidebar_toggle.setAttribute(
        "aria-label",
        collapsed ? "사이드바 펼치기" : "사이드바 접기"
    )
})

//프로젝트 
const project_list = document.querySelector("#project-list")
const btn_add_project = document.querySelector("#add-proejct")
const btn_cancel_project = document.querySelector("#cancel-project")
const project_form = document.querySelector("#project-form")
const dialog_project = document.querySelector("#project-dialog")

btn_add_project.addEventListener("click", (e) => {
    dialog_project.showModal()
})
btn_cancel_project.addEventListener("click", (e) => {
    dialog_project.close()
})
project_form.addEventListener("submit",(e) => {
    e.preventDefault()

    const project_name = project_form.projectName.value
    const project_description = project_form.projectDescription.value
    // const project_id = crypto.randomUUID() api로 받기!

    // api호출 코드

    const new_project = document.createElement("details")
    new_project.id = project_id
    new_project.innerHTML = `<summary class="project-name">${project_name}</summary>`
    project_list.appendChild(new_project)

    project_form.reset()
    dialog_project.close()
})

//채팅
const chat_list = document.querySelector("#chat-list")

