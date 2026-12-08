import { RunBrowserApp } from './RunBrowserApp'
import { UploadFirstApp } from './UploadFirstApp'
import { appMode } from './utils/mode'

// read once at startup: the mode is fixed for the life of the page
const MODE = appMode(window.location.search)

function App() {
  return MODE === 'runs' ? <RunBrowserApp /> : <UploadFirstApp />
}

export default App
