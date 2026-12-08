/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { Component, ErrorInfo, ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.tsx';
import './index.css';

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  public state: ErrorBoundaryState = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('QuantLab Uncaught UI Error:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#080c14] text-slate-200 flex flex-col items-center justify-center p-6 font-mono selection:bg-rose-500 selection:text-white">
          <div className="max-w-xl w-full bg-[#111827] border border-rose-800/80 rounded-2xl p-8 shadow-2xl space-y-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-rose-950/80 border border-rose-700/60 flex items-center justify-center text-rose-400 font-bold text-lg">
                !
              </div>
              <div>
                <h1 className="text-base font-bold text-white tracking-wide uppercase">
                  Error de Renderizado en la Interfaz
                </h1>
                <p className="text-xs text-slate-400">
                  QuantLab UI capturada por el Error Boundary institucional
                </p>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-[#090d16] border border-rose-900/40 text-xs text-rose-300 overflow-x-auto whitespace-pre-wrap leading-relaxed">
              {this.state.error?.message || 'Error desconocido durante el ciclo de renderizado.'}
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => {
                  this.setState({ hasError: false, error: null });
                  window.location.reload();
                }}
                className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold rounded-lg transition-colors cursor-pointer shadow-lg shadow-rose-900/30"
              >
                Reiniciar Aplicación
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

createRoot(document.getElementById('root')!).render(
  <ErrorBoundary>
    <App />
  </ErrorBoundary>
);
