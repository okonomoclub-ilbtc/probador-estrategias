/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { Activity, Play } from 'lucide-react';

interface HeaderProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  onRunTorture: () => void;
  isRunning: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  setActiveTab,
  onRunTorture,
  isRunning
}) => {
  return (
    <header className="flex items-center justify-between gap-8 px-6 py-4 bg-[#0d1322] border-b border-slate-800 shrink-0">
      {/* Zone 1: Single text element wordmark in display typography */}
      <a
        href="#"
        onClick={(e) => {
          e.preventDefault();
          setActiveTab('overview');
        }}
        className="flex items-center gap-2.5 text-lg font-bold tracking-tight text-white whitespace-nowrap shrink-0 hover:text-cyan-400 transition-colors"
      >
        <Activity className="w-5 h-5 text-cyan-400 stroke-[2.2]" />
        <span>QuantLab Institutional</span>
      </a>

      {/* Zone 2: 5 clean single-line text navigation links */}
      <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-400">
        <button
          onClick={() => setActiveTab('overview')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'overview' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Resumen Pipeline
        </button>
        <button
          onClick={() => setActiveTab('phase1')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'phase1' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Fase 1: Robustez
        </button>
        <button
          onClick={() => setActiveTab('phase2')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'phase2' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Fase 2: Filtro Institucional
        </button>
        <button
          onClick={() => setActiveTab('phase3')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'phase3' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Fase 3: ADN &amp; Enrutamiento
        </button>
        <button
          onClick={() => setActiveTab('phase4')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'phase4' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Fase 4: Despliegue &amp; Pine
        </button>
        <button
          onClick={() => setActiveTab('literature')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'literature' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Fundamentos Científicos
        </button>
        <button
          onClick={() => setActiveTab('python_code')}
          className={`hover:text-white transition-colors whitespace-nowrap shrink-0 ${
            activeTab === 'python_code' ? 'text-cyan-400 font-semibold' : ''
          }`}
        >
          Módulos Python
        </button>
      </nav>

      {/* Zone 3: 1 primary action button */}
      <div className="flex items-center gap-3 shrink-0">
        <button
          onClick={onRunTorture}
          disabled={isRunning}
          className="flex items-center gap-2 px-4 py-2 text-xs font-semibold tracking-wide text-white bg-cyan-600 hover:bg-cyan-500 rounded-lg shadow-sm transition-all whitespace-nowrap shrink-0 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
        >
          <Play className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : ''}`} />
          <span>{isRunning ? 'Torturando...' : 'Ejecutar Tortura Estadística'}</span>
        </button>
      </div>
    </header>
  );
};
