/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { SCIENTIFIC_PAPERS } from '../quant_engine/scientific_literature';
import { ScientificPaper } from '../quant_engine/types';
import { BookOpen, ExternalLink, Bookmark, CheckSquare } from 'lucide-react';

export const LiteratureView: React.FC = () => {
  const [filterPhase, setFilterPhase] = useState<string>('ALL');
  const [selectedPaper, setSelectedPaper] = useState<ScientificPaper | null>(SCIENTIFIC_PAPERS[0]);

  const filtered = filterPhase === 'ALL'
    ? SCIENTIFIC_PAPERS
    : SCIENTIFIC_PAPERS.filter(p => p.pipelinePhase === filterPhase);

  return (
    <div className="space-y-6">
      {/* Header Info Banner */}
      <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-2">
        <div className="flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          <h2 className="text-lg font-bold text-white tracking-tight">
            Fundamentos Científicos y Literatura Peer-Reviewed
          </h2>
        </div>
        <p className="text-xs text-slate-300 leading-relaxed max-w-4xl">
          El núcleo algorítmico de QuantLab rechaza las opiniones subjetivas y el análisis técnico discrecional. Toda prueba, penalización por latencia, embargo temporal y enrutamiento fractal se deriva directamente de publicaciones académicas con rigor formal en finanzas cuantitativas.
        </p>

        {/* Phase Filter Buttons */}
        <div className="flex flex-wrap items-center gap-1.5 pt-2">
          <button
            onClick={() => setFilterPhase('ALL')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
              filterPhase === 'ALL'
                ? 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                : 'text-slate-400 hover:text-white bg-slate-800/40'
            }`}
          >
            Todos los Papers ({SCIENTIFIC_PAPERS.length})
          </button>
          <button
            onClick={() => setFilterPhase('FASE 1')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
              filterPhase === 'FASE 1'
                ? 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                : 'text-slate-400 hover:text-white bg-slate-800/40'
            }`}
          >
            Fase 1: Robustez
          </button>
          <button
            onClick={() => setFilterPhase('FASE 2')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
              filterPhase === 'FASE 2'
                ? 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                : 'text-slate-400 hover:text-white bg-slate-800/40'
            }`}
          >
            Fase 2: Filtro Institucional
          </button>
          <button
            onClick={() => setFilterPhase('FASE 3')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
              filterPhase === 'FASE 3'
                ? 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                : 'text-slate-400 hover:text-white bg-slate-800/40'
            }`}
          >
            Fase 3: ADN &amp; Enrutamiento
          </button>
        </div>
      </div>

      {/* 2-Column Split: Papers List + Detail Viewer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Papers List (5 cols) */}
        <div className="lg:col-span-5 space-y-3">
          {filtered.map((paper) => {
            const isSelected = selectedPaper?.id === paper.id;
            return (
              <div
                key={paper.id}
                onClick={() => setSelectedPaper(paper)}
                className={`p-4 rounded-xl border transition-all cursor-pointer ${
                  isSelected
                    ? 'bg-[#131d33] border-cyan-500/80 shadow-md ring-1 ring-cyan-500/30'
                    : 'bg-[#111827] border-slate-800 hover:border-slate-700 hover:bg-[#131c2e]'
                }`}
              >
                <div className="flex items-center justify-between text-[11px] font-mono text-cyan-400 mb-1">
                  <span>{paper.pipelinePhase}</span>
                  <span className="text-slate-400">{paper.year}</span>
                </div>
                <h4 className="text-sm font-semibold text-white tracking-tight line-clamp-1">
                  {paper.title}
                </h4>
                <div className="text-xs text-slate-400 font-mono mt-1">
                  {paper.authors}
                </div>
                <div className="text-[11px] text-slate-400 mt-2 flex items-center gap-1.5">
                  <Bookmark className="w-3 h-3 text-cyan-400 shrink-0" />
                  <span className="truncate">{paper.moduleAttached}</span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right Column: In-Depth Paper Inspector (7 cols) */}
        <div className="lg:col-span-7">
          {selectedPaper ? (
            <div className="p-6 rounded-xl bg-[#111827] border border-slate-800 space-y-5">
              <div>
                <div className="flex items-center gap-2 text-xs font-semibold text-cyan-400 uppercase tracking-wider">
                  <span>{selectedPaper.pipelinePhase}</span>
                  <span aria-hidden="true">·</span>
                  <span>{selectedPaper.journal}</span>
                </div>
                <h3 className="text-xl font-bold text-white tracking-tight mt-1">
                  {selectedPaper.title}
                </h3>
                <div className="text-xs text-slate-300 font-mono mt-1.5">
                  Autores: {selectedPaper.authors} ({selectedPaper.year})
                </div>
              </div>

              {/* Module Attached */}
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800 flex items-center justify-between text-xs">
                <span className="text-slate-400">Módulo del Pipeline:</span>
                <span className="font-semibold text-cyan-300 font-mono">
                  {selectedPaper.moduleAttached}
                </span>
              </div>

              {/* Mathematical Formulation */}
              <div className="space-y-2">
                <div className="text-xs font-semibold text-slate-300 uppercase tracking-wide">
                  Formulación Matemática Implementada
                </div>
                <div className="p-4 bg-[#080c14] rounded-lg border border-slate-800 font-mono text-xs text-emerald-300 overflow-x-auto leading-relaxed">
                  {selectedPaper.mathematicalFormula}
                </div>
              </div>

              {/* Institutional Threshold */}
              <div className="space-y-2">
                <div className="text-xs font-semibold text-slate-300 uppercase tracking-wide">
                  Umbral Institucional de Rechazo / Aceptación
                </div>
                <div className="p-3.5 bg-rose-950/20 rounded-lg border border-rose-900/40 text-xs font-mono text-rose-200">
                  {selectedPaper.institutionalThreshold}
                </div>
              </div>

              {/* Methodological Critique */}
              <div className="space-y-2">
                <div className="text-xs font-semibold text-slate-300 uppercase tracking-wide">
                  Fundamentación y Crítica al Trading Discrecional
                </div>
                <p className="text-xs text-slate-300 leading-relaxed bg-[#0b0f19] p-4 rounded-lg border border-slate-800">
                  {selectedPaper.methodologicalCritique}
                </p>
              </div>

              {/* Formal Citation Record */}
              <div className="pt-3 border-t border-slate-800 text-[11px] text-slate-400 font-mono">
                <span className="text-slate-500">Cita Bibliográfica Formal: </span>
                <p className="mt-1 text-slate-300 select-all">{selectedPaper.citation}</p>
                {selectedPaper.doi && (
                  <div className="mt-1 text-cyan-400 flex items-center gap-1">
                    <span>DOI: {selectedPaper.doi}</span>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="p-12 text-center text-slate-500 font-mono text-xs border border-dashed border-slate-800 rounded-xl">
              Selecciona un paper científico para inspeccionar su metodología matemática.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
