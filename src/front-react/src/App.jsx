import './App.css'

import { useState, useEffect } from "react"

import Nav from "./Nav(component)/Nav"
import Main from "./Main(component)/Main"



function App() {
  const [project_list, setProjectList] = useState([])
  const [chat_list, setChatList] = useState([])

  function get_project_list() {
    
  }

  function get_chat_list() {
    
  }

  useEffect(() => {
  async function load() {
    await get_project_list();
    await get_chat_list();
  }

  load();
}, []);

  return (
    <>
        <Nav />
        <Main />
    </>
  )
}
export default App
