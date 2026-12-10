import { lazy, Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import { Skeleton } from './components/ui'
const P = (f: () => Promise<any>, n: string) => lazy(() => f().then(m => ({ default: m[n] })))
const Landing = P(() => import('./pages/Public'), 'Landing'), Login = P(() => import('./pages/Public'), 'Login'), Register = P(() => import('./pages/Public'), 'Register'), Forgot = P(() => import('./pages/Public'), 'Forgot'), Reset = P(() => import('./pages/Public'), 'Reset'), Verify = P(() => import('./pages/Public'), 'Verify'), Legal = P(() => import('./pages/Public'), 'Legal'), Scoring = P(() => import('./pages/Public'), 'Scoring')
const Dashboard = P(() => import('./pages/Core'), 'Dashboard'), Analytics = P(() => import('./pages/Core'), 'Analytics'), Profile = P(() => import('./pages/Core'), 'Profile'), SettingsPage = P(() => import('./pages/Core'), 'SettingsPage'), Help = P(() => import('./pages/Core'), 'Help'), Credits = P(() => import('./pages/Core'), 'Credits')
const Resume = P(() => import('./pages/Career'), 'Resume'), GithubPage = P(() => import('./pages/Career'), 'GithubPage'), Jobs = P(() => import('./pages/Career'), 'Jobs'), Interview = P(() => import('./pages/Career'), 'Interview'), Skills = P(() => import('./pages/Career'), 'Skills'), Assistant = P(() => import('./pages/Career'), 'Assistant')
const StudioHome = P(() => import('./pages/Studio'), 'StudioHome'), DocList = P(() => import('./pages/Studio'), 'DocList'), NewDoc = P(() => import('./pages/Studio'), 'NewDoc'), Editor = P(() => import('./pages/Studio'), 'Editor'), PdfTools = P(() => import('./pages/Studio'), 'PdfTools'), Tools = P(() => import('./pages/Tools'), 'Tools'), Converter = P(() => import('./pages/Studio'), 'Converter')
const Admin = P(() => import('./pages/Admin'), 'Admin')

export default function App() {
  return (
    <Suspense fallback={<div className="main"><Skeleton /></div>}>
      <Routes>
        <Route path="/" element={<Landing />} /><Route path="/login" element={<Login />} /><Route path="/register" element={<Register />} />
        <Route path="/forgot" element={<Forgot />} /><Route path="/reset" element={<Reset />} /><Route path="/verify" element={<Verify />} />
        <Route path="/privacy" element={<Legal kind="privacy" />} /><Route path="/terms" element={<Legal kind="terms" />} /><Route path="/contact" element={<Legal kind="contact" />} /><Route path="/refund" element={<Legal kind="refund" />} /><Route path="/how-scoring-works" element={<Scoring />} />
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} /><Route path="/analytics" element={<Analytics />} />
          <Route path="/assistant" element={<Assistant />} /><Route path="/resume" element={<Resume />} /><Route path="/github" element={<GithubPage />} />
          <Route path="/jobs" element={<Jobs />} /><Route path="/interview" element={<Interview />} /><Route path="/skills" element={<Skills />} />
          <Route path="/studio" element={<StudioHome />} /><Route path="/studio/docs" element={<DocList title="My Documents" />} /><Route path="/studio/new" element={<NewDoc />} />
          <Route path="/studio/presentations" element={<DocList title="Presentations" kind="pptx" />} /><Route path="/studio/spreadsheets" element={<DocList title="Spreadsheets" kind="xlsx" />} />
          <Route path="/studio/doc/:id" element={<Editor />} /><Route path="/studio/pdf" element={<PdfTools />} /><Route path="/studio/merge" element={<Tools />} /><Route path="/studio/convert" element={<Converter />} />
          <Route path="/profile" element={<Profile />} /><Route path="/credits" element={<Credits view="credits" />} /><Route path="/pricing" element={<Credits view="pricing" />} /><Route path="/payments" element={<Credits view="payments" />} />
          <Route path="/settings" element={<SettingsPage />} /><Route path="/help" element={<Help />} /><Route path="/admin" element={<Admin />} />
        </Route>
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Suspense>
  )
}
