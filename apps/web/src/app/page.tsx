"use client";

import React, { useState, useEffect, useRef } from 'react';
import { Send, FileText, Download, User, Bot, Sparkles, Loader2, ChevronRight, CheckCircle2 } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion, AnimatePresence } from 'framer-motion';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  status?: 'pending' | 'completed';
}

export default function DocAgentPage() {
  const [messages, setMessages] = useState<Message[]>([
    { id: '1', role: 'assistant', content: '안녕하세요! 어떤 종류의 문서를 작성을 도와드릴까요? (보고서, 계약서, 기획서 등)' }
  ]);
  const [input, setInput] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentDoc, setCurrentDoc] = useState('# 문서 초안\n\n에이전트와 대화를 시작하면 여기에 문서 내용이 생성됩니다.');
  const [structuredData, setStructuredData] = useState<any>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMsg: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsGenerating(true);

    try {
      const response = await fetch('http://localhost:8001/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: [...messages, userMsg].map(m => ({ role: m.role, content: m.content })) }),
      });
      const data = await response.json();
      
      const fullContent = data.content;
      
      // JSON 블록 추출 시도
      const jsonMatch = fullContent.match(/```json\n([\s\S]*?)```/);
      
      if (jsonMatch) {
        try {
          const parsed = JSON.parse(jsonMatch[1].trim());
          setStructuredData(parsed);
          // 다운로드용 MD 생성 (폴백용)
          setCurrentDoc(fullContent);
          setMessages(prev => [...prev, { 
            id: (Date.now() + 1).toString(), 
            role: 'assistant', 
            content: "문서 구조를 설계했습니다. 우측 프리뷰를 확인해주세요." 
          }]);
          setIsGenerating(false);
          return;
        } catch (e) {
          console.error("JSON Parsing Error", e);
        }
      }

      // 기존 Markdown 추출 로직 (폴백)
      const mdMatch = fullContent.match(/```markdown\n([\s\S]*?)```/) || fullContent.match(/```([\s\S]*?)```/);
      
      let displayContent = fullContent;
      let extractedDoc = '';

      if (mdMatch) {
        const parts = fullContent.split(mdMatch[0]);
        displayContent = parts[0].trim() || "문서 초안을 작성했습니다.";
        extractedDoc = mdMatch[1].trim();
      }

      setMessages(prev => [...prev, { 
        id: (Date.now() + 1).toString(), 
        role: 'assistant', 
        content: displayContent 
      }]);
      
      if (extractedDoc) {
        setCurrentDoc(extractedDoc);
        setStructuredData(null); // Markdown 모드로 전환
      }
    } catch (err) {
      console.error("Chat Error:", err);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDownload = async (format: string) => {
    try {
      const genResponse = await fetch('http://localhost:8001/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: currentDoc, format }),
      });
      const genData = await genResponse.json();
      
      if (genData.status === 'success') {
        window.open(`http://localhost:8001/download/${format}/${genData.file_id}`, '_blank');
      }
    } catch (error) {
      console.error("Download Error:", error);
    }
  };

  return (
    <main className="flex h-screen w-full bg-[#0a0a0a] text-white overflow-hidden font-sans">
      {/* Sidebar / Chat Area */}
      <div className="w-[450px] border-r border-white/10 flex flex-col bg-[#0f0f0f]/50 backdrop-blur-xl">
        <div className="p-6 border-b border-white/10 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold">DocAgent POC v7</h1>
              <p className="text-xs text-slate-400">Advanced JSON Document Engine</p>
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-6 scrollbar-hide">
          <AnimatePresence>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={cn(
                  "flex items-start gap-3",
                  msg.role === 'user' ? "flex-row-reverse" : "flex-row"
                )}
              >
                <div className={cn(
                  "w-8 h-8 rounded-full flex items-center justify-center shrink-0",
                  msg.role === 'user' ? "bg-white/10" : "bg-blue-600/20 text-blue-400"
                )}>
                  {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                </div>
                <div className={cn(
                  "max-w-[80%] p-3 rounded-2xl text-sm leading-relaxed",
                  msg.role === 'user' ? "bg-white/5 border border-white/10 rounded-tr-none" : "bg-blue-600/10 border border-blue-500/20 rounded-tl-none"
                )}>
                  {msg.content}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
          <div ref={chatEndRef} />
        </div>

        <div className="p-4 border-t border-white/10">
          <div className="relative group">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  // 한글 입력 중 엔터 시 중복 전송 방지
                  if (e.nativeEvent.isComposing) return;
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="문서의 용도나 내용을 설명해 주세요..."
              className="w-full bg-white/5 border border-white/10 rounded-2xl py-4 pl-5 pr-12 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all placeholder:text-white/20"
            />
            <button 
              onClick={handleSend}
              disabled={isGenerating}
              className="absolute right-3 top-1/2 -translate-y-1/2 w-9 h-9 bg-blue-600 hover:bg-blue-500 rounded-xl flex items-center justify-center transition-colors disabled:opacity-50"
            >
              {isGenerating ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Main Preview Area */}
      <div className="flex-1 flex flex-col bg-[#050505] relative">
        <div className="p-6 border-b border-white/5 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="px-3 py-1 rounded-full bg-white/5 border border-white/10 text-xs font-medium text-white/60">
              Markdown Preview
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex rounded-xl overflow-hidden border border-white/10">
              <button 
                onClick={() => handleDownload('docx')}
                className="px-4 py-2 text-xs font-medium bg-white/10 hover:bg-white/20 transition-colors border-r border-white/10 flex items-center gap-2"
              >
                <FileText size={14} /> DOCX
              </button>
              <button 
                onClick={() => handleDownload('hwpx')}
                className="px-4 py-2 text-xs font-medium bg-white/10 hover:bg-white/20 transition-colors border-r border-white/10 flex items-center gap-2"
              >
                <FileText size={14} /> HWPX
              </button>
              <button 
                onClick={() => handleDownload('pdf')}
                className="px-4 py-2 text-xs font-medium bg-white/10 hover:bg-white/20 transition-colors flex items-center gap-2"
              >
                <FileText size={14} /> PDF
              </button>
            </div>
            <button 
              onClick={() => handleDownload('docx')}
              className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold flex items-center gap-2 transition-all shadow-lg shadow-blue-500/20"
            >
              <Download size={14} /> Download Final Doc
            </button>
          </div>
        </div>

        <div className="flex-1 p-8 overflow-y-auto bg-[#222]">
          <style dangerouslySetInnerHTML={{ __html: `
            @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;700&display=swap');
            .official-doc {
              font-family: 'Noto Serif KR', 'Batang', serif !important;
              line-height: 1.8 !important;
              color: #111 !important;
            }
            .official-doc h1 { text-align: center; font-size: 2.2em; margin-bottom: 40px; border-bottom: 3px double #000; padding-bottom: 15px; }
            .official-doc h2 { font-size: 1.6em; margin-top: 35px; border-bottom: 1px solid #ddd; padding-bottom: 8px; }
            .official-doc table { border-collapse: collapse; width: 100%; margin: 20px 0; border: 1.5px solid #000; }
            .official-doc th, .official-doc td { border: 1px solid #aaa; padding: 10px; font-size: 0.95em; }
            .official-doc th { background-color: #f2f2f2; font-weight: bold; text-align: center; }
            .official-doc center h1 { text-align: center; }
          `}} />
          <div className="max-w-[850px] mx-auto bg-white p-[60px] min-h-[1100px] shadow-2xl animate-fade-in official-doc rounded-sm relative">
            <div className="prose prose-slate max-w-none">
              {structuredData ? (
                <div className="space-y-8">
                  <h1 className="text-center text-4xl font-bold mb-12 pb-4 border-b-4 border-double border-black">
                    {structuredData.title}
                  </h1>
                  {structuredData.elements.map((el: any, idx: number) => (
                    <div key={idx}>
                      {el.type === 'paragraph' && <p className="text-lg leading-relaxed">{el.text}</p>}
                      {el.type === 'article' && (
                        <div className="mt-8">
                          <h3 className="text-xl font-bold mb-2">제 {el.number} 조 ({el.title})</h3>
                          <p className="pl-4 border-l-2 border-slate-200">{el.content}</p>
                        </div>
                      )}
                      {el.type === 'table' && (
                        <table className="w-full border-2 border-black mt-4">
                          <thead>
                            <tr className="bg-slate-100">
                              {el.headers.map((h: string, i: number) => (
                                <th key={i} className="border border-slate-300 p-3 text-center font-bold">{h}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {el.rows.map((row: string[], i: number) => (
                              <tr key={i}>
                                {row.map((cell: string, j: number) => (
                                  <td key={j} className="border border-slate-300 p-3">{cell}</td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                      {el.type === 'signature_grid' && (
                        <div className="grid grid-cols-2 gap-12 mt-20 pt-10 border-t-2 border-slate-100">
                          {el.parties.map((p: any, i: number) => (
                            <div key={i} className="space-y-8">
                              <div className="flex justify-between border-b border-black pb-2">
                                <span className="font-bold text-lg">{p.label}</span>
                                <span className="text-slate-400">성명: {p.name}</span>
                              </div>
                              <div className="h-20 flex items-end justify-end text-slate-300 text-sm">
                                (인/서명)
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                      {el.type === 'horizontal_line' && <hr className="my-10 border-slate-200" />}
                    </div>
                  ))}
                </div>
              ) : (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {currentDoc}
                </ReactMarkdown>
              )}
            </div>
          </div>
        </div>

        {/* Decorative Background Elements */}
        <div className="absolute top-1/4 -right-20 w-64 h-64 bg-blue-600/10 blur-[100px] rounded-full" />
        <div className="absolute bottom-1/4 -left-20 w-80 h-80 bg-purple-600/10 blur-[100px] rounded-full" />
      </div>
    </main>
  );
}
