import { useEffect, useState } from 'react'
import axios from 'axios'

import {
  GraduationCap,
  Server,
  Database,
  ShieldCheck
} from 'lucide-react'

const API_URL = import.meta.env.VITE_API_URL

function App() {

  const [backend, setBackend] = useState('Checking...')
  const [database, setDatabase] = useState('Checking...')

  useEffect(() => {

    axios.get(`${API_URL}/health`)
      .then(() => setBackend('Connected'))
      .catch(() => setBackend('Disconnected'))

    axios.get(`${API_URL}/health/database`)
      .then(() => setDatabase('Connected'))
      .catch(() => setDatabase('Disconnected'))

  }, [])

  const cards = [
    {
      title: 'Backend API',
      status: backend,
      icon: Server
    },
    {
      title: 'PostgreSQL Database',
      status: database,
      icon: Database
    },
    {
      title: 'Authentication',
      status: 'Pending Implementation',
      icon: ShieldCheck
    }
  ]

  return (

    <div className="min-h-screen bg-slate-100">

      <header className="bg-slate-900 text-white p-6">

        <div className="flex items-center gap-3">

          <GraduationCap size={36} />

          <div>
            <h1 className="text-2xl font-bold">
              EduFinance ERP
            </h1>

            <p className="text-slate-300">
              Fee and Financial Management System
            </p>
          </div>

        </div>

      </header>

      <main className="max-w-6xl mx-auto p-8">

        <h2 className="text-3xl font-bold text-slate-800">
          System Overview
        </h2>

        <p className="text-slate-500 mt-2 mb-8">
          Development Environment Dashboard
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

          {cards.map(({ title, status, icon: Icon }) => (

            <div
              key={title}
              className="bg-white rounded-xl shadow-sm p-6"
            >

              <Icon
                size={32}
                className="text-blue-600 mb-4"
              />

              <h3 className="font-semibold text-slate-800">
                {title}
              </h3>

              <p className={`mt-2 font-medium ${
                status === 'Connected'
                  ? 'text-green-600'
                  : status === 'Disconnected'
                  ? 'text-red-600'
                  : 'text-amber-600'
              }`}>
                {status}
              </p>

            </div>

          ))}

        </div>

        <div className="bg-white rounded-xl p-6 mt-8">

          <h2 className="text-xl font-bold">
            Project Initialization
          </h2>

          <p className="text-slate-600 mt-3">
            React frontend, FastAPI backend and PostgreSQL
            database have been configured for EduFinance ERP.
          </p>

        </div>

      </main>

    </div>

  )
}

export default App