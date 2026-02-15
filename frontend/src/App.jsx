import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import ResumeRenderer from './components/ResumeRenderer';
import { FileText, Upload, Download, Loader2, CheckCircle, AlertTriangle, Search, PenTool, FileSearch, ShieldCheck, MessageCircle, Send, Star, Briefcase, History, Layout, ChevronRight } from 'lucide-react';
import './App.css';

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

function App() {
    const [file, setFile] = useState(null);
    const [jdText, setJdText] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [result, setResult] = useState(null);
    const [status, setStatus] = useState('');
    const [activeStep, setActiveStep] = useState(-1);
    const [activeTab, setActiveTab] = useState('resume');

    // Chat
    const [chatMessages, setChatMessages] = useState([]);
    const [chatInput, setChatInput] = useState('');
    const [isChatLoading, setIsChatLoading] = useState(false);
    const chatEndRef = useRef(null);

    // Sessions & Templates
    const [savedSessions, setSavedSessions] = useState([]);
    const [templates, setTemplates] = useState([]);
    const [activeTemplate, setActiveTemplate] = useState('modern');
    const [showHistory, setShowHistory] = useState(false);

    const steps = [
        { name: "Parse", icon: <FileText size={16} /> },
        { name: "Analyze", icon: <FileSearch size={16} /> },
        { name: "Research", icon: <Search size={16} /> },
        { name: "Gap", icon: <AlertTriangle size={16} /> },
        { name: "Rewrite", icon: <PenTool size={16} /> },
        { name: "Verify", icon: <ShieldCheck size={16} /> },
        { name: "Evaluate", icon: <Star size={16} /> },
        { name: "Interview", icon: <Briefcase size={16} /> }
    ];

    // Load sessions & templates on mount
    useEffect(() => {
        axios.get(`${API}/sessions`).then(r => setSavedSessions(r.data.sessions || [])).catch(() => { });
        axios.get(`${API}/templates`).then(r => setTemplates(r.data.templates || [])).catch(() => { });
    }, []);

    const handleFileChange = (e) => {
        if (e.target.files) setFile(e.target.files[0]);
    };

    useEffect(() => {
        let interval;
        if (isLoading && activeStep < steps.length - 1) {
            interval = setInterval(() => {
                setActiveStep((prev) => prev < steps.length - 1 ? prev + 1 : prev);
            }, 4000);
        } else if (!isLoading && result) {
            setActiveStep(steps.length);
        }
        return () => clearInterval(interval);
    }, [isLoading, result]);

    useEffect(() => {
        chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [chatMessages]);

    const handleOptimize = async () => {
        if (!file || !jdText) return alert("Please provide both a resume and a job description.");

        setIsLoading(true);
        setActiveStep(0);
        setStatus("Running Multi-Agent Workflow...");
        setResult(null);
        setChatMessages([]);

        const formData = new FormData();
        formData.append("resume_file", file);
        formData.append("jd_text", jdText);

        try {
            const response = await axios.post(`${API}/optimize`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });
            setResult(response.data);
            setStatus("Optimization Complete!");
            setActiveTemplate('modern');
            setChatMessages([{
                role: 'assistant',
                content: "✅ Your resume has been optimized! You can now ask me to make specific edits.\n\nTry: \"Shorten the summary\", \"Add more keywords\", \"Make it more concise\""
            }]);
            // Refresh sessions list
            axios.get(`${API}/sessions`).then(r => setSavedSessions(r.data.sessions || [])).catch(() => { });
        } catch (error) {
            setStatus("Error occurred. Please try again.");
        } finally {
            setIsLoading(false);
        }
    };

    const loadSession = async (sessionId) => {
        try {
            const response = await axios.get(`${API}/sessions/${sessionId}`);
            setResult(response.data);
            setActiveTemplate(response.data.template || 'modern');
            setActiveStep(steps.length);
            setStatus("Session loaded!");
            setShowHistory(false);
            setChatMessages([{
                role: 'assistant',
                content: "📂 Previous session loaded! You can continue editing or switch the PDF template."
            }]);
        } catch {
            setStatus("Failed to load session.");
        }
    };

    const changeTemplate = async (templateId) => {
        if (!result?.session_id) return;
        setActiveTemplate(templateId);
        try {
            const response = await axios.post(`${API}/change-template`, {
                session_id: result.session_id,
                template: templateId,
            });
            if (response.data.pdf_url) {
                setResult(prev => ({ ...prev, pdf_url: response.data.pdf_url }));
            }
        } catch {
            setStatus("Failed to change template.");
        }
    };

    const handleChat = async () => {
        if (!chatInput.trim() || !result?.session_id) return;
        const userMsg = chatInput.trim();
        setChatInput('');
        setChatMessages(prev => [...prev, { role: 'user', content: userMsg }]);
        setIsChatLoading(true);
        try {
            const response = await axios.post(`${API}/chat`, {
                session_id: result.session_id,
                message: userMsg,
            });
            const data = response.data;
            setChatMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
            if (data.is_resume_edit && data.updated_resume) {
                setResult(prev => ({ ...prev, optimized_resume: data.updated_resume, pdf_url: data.pdf_url }));
            }
        } catch (error) {
            setChatMessages(prev => [...prev, { role: 'assistant', content: "❌ Error: " + (error.response?.data?.message || "Something went wrong.") }]);
        } finally {
            setIsChatLoading(false);
        }
    };

    return (
        <div className="app-container">
            {/* Sidebar */}
            <div className="sidebar">
                <div className="logo">
                    <FileText size={24} />
                    <h1>CV Agent</h1>
                </div>
                <p className="tagline">Powered by Gemini AI</p>

                {/* History Toggle */}
                <button className="btn-history" onClick={() => setShowHistory(!showHistory)}>
                    <History size={16} /> Saved Jobs ({savedSessions.length})
                    <ChevronRight size={14} className={showHistory ? 'rotated' : ''} />
                </button>

                {showHistory && (
                    <div className="history-list">
                        {savedSessions.length === 0 ? (
                            <p className="no-sessions">No saved sessions yet</p>
                        ) : (
                            savedSessions.map((s) => (
                                <button key={s.session_id} className="history-item" onClick={() => loadSession(s.session_id)}>
                                    <span className="history-title">{s.job_title}</span>
                                    <span className="history-date">{new Date(s.created_at).toLocaleDateString()}</span>
                                </button>
                            ))
                        )}
                    </div>
                )}

                {/* Stepper */}
                <div className="stepper">
                    {steps.map((step, i) => (
                        <div key={i} className={`step ${i <= activeStep ? 'active' : ''} ${i === activeStep && isLoading ? 'current' : ''}`}>
                            <div className="step-icon">{step.icon}</div>
                            <span className="step-name">{step.name}</span>
                        </div>
                    ))}
                </div>

                <div className="upload-section">
                    <h3><Upload size={16} /> Upload Resume</h3>
                    <label className="file-label">
                        <input type="file" onChange={handleFileChange} accept=".pdf,.docx,.txt" />
                        {file ? file.name : "Choose file..."}
                    </label>
                </div>

                <div className="jd-section">
                    <h3>Job Description</h3>
                    <textarea value={jdText} onChange={(e) => setJdText(e.target.value)} placeholder="Paste the Job Description here..." rows={5} />
                </div>

                <button className="btn-primary" onClick={handleOptimize} disabled={isLoading}>
                    {isLoading ? <><Loader2 className="spin" size={18} /> Processing...</> : "Optimize Resume 🚀"}
                </button>

                {status && <div className="status-msg">{status}</div>}
            </div>

            {/* Main Content */}
            <div className="main-content">
                {!result ? (
                    <div className="empty-state">
                        <FileText size={64} strokeWidth={1} />
                        <h2>Upload your resume to get started</h2>
                        <p>Our multi-agent AI will analyze, optimize, and evaluate your CV</p>
                    </div>
                ) : (
                    <>
                        {/* Tabs */}
                        <div className="tabs">
                            <button className={activeTab === 'resume' ? 'tab active' : 'tab'} onClick={() => setActiveTab('resume')}>
                                <FileText size={15} /> Resume
                            </button>
                            <button className={activeTab === 'evaluation' ? 'tab active' : 'tab'} onClick={() => setActiveTab('evaluation')}>
                                <Star size={15} /> Evaluation
                            </button>
                            <button className={activeTab === 'interview' ? 'tab active' : 'tab'} onClick={() => setActiveTab('interview')}>
                                <Briefcase size={15} /> Interview
                            </button>
                            <button className={activeTab === 'chat' ? 'tab active' : 'tab'} onClick={() => setActiveTab('chat')}>
                                <MessageCircle size={15} /> Chat
                            </button>
                            <button className={activeTab === 'templates' ? 'tab active' : 'tab'} onClick={() => setActiveTab('templates')}>
                                <Layout size={15} /> Templates
                            </button>
                        </div>

                        {/* Tab Content */}
                        <div className="tab-content">
                            {activeTab === 'resume' && (
                                <div className="resume-panel">
                                    <div className="panel-header">
                                        <h3>Optimized Resume</h3>
                                        {result.pdf_url && (
                                            <a href={`${API}${result.pdf_url}`} target="_blank" className="btn-download">
                                                <Download size={16} /> Download PDF
                                            </a>
                                        )}
                                    </div>
                                    <div className="resume-content">
                                        <ResumeRenderer content={result.optimized_resume} />
                                    </div>
                                    <div className="analysis-bar">
                                        <div className="analysis-item">
                                            <span className="label">Missing Skills</span>
                                            <span className="value warn">{result.gap_analysis?.missing_skills?.length || 0}</span>
                                        </div>
                                        <div className="analysis-item">
                                            <span className="label">Verification</span>
                                            <span className={`value ${result.verification_result?.is_safe ? 'good' : 'warn'}`}>
                                                {result.verification_result?.is_safe ? '✅ Passed' : '⚠️ Issues'}
                                            </span>
                                        </div>
                                        <div className="analysis-item">
                                            <span className="label">Template</span>
                                            <span className="value">{activeTemplate}</span>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {activeTab === 'evaluation' && (
                                <div className="eval-panel">
                                    <h3><Star size={20} /> CV Evaluation Report</h3>
                                    <div className="eval-content">
                                        <ResumeRenderer content={result.cv_evaluation || "No evaluation available."} />
                                    </div>
                                </div>
                            )}

                            {activeTab === 'interview' && (
                                <div className="interview-panel">
                                    <h3><Briefcase size={20} /> Interview Preparation</h3>
                                    <div className="interview-content">
                                        <ResumeRenderer content={result.interview_questions || "No questions generated."} />
                                    </div>
                                </div>
                            )}

                            {activeTab === 'chat' && (
                                <div className="chat-panel">
                                    <div className="chat-messages">
                                        {chatMessages.map((msg, i) => (
                                            <div key={i} className={`chat-msg ${msg.role}`}>
                                                <div className="msg-bubble">
                                                    {msg.role === 'assistant' ? <ResumeRenderer content={msg.content} /> : <p>{msg.content}</p>}
                                                </div>
                                            </div>
                                        ))}
                                        {isChatLoading && (
                                            <div className="chat-msg assistant">
                                                <div className="msg-bubble typing"><Loader2 className="spin" size={16} /> Thinking...</div>
                                            </div>
                                        )}
                                        <div ref={chatEndRef} />
                                    </div>
                                    <div className="chat-input-bar">
                                        <input type="text" value={chatInput} onChange={(e) => setChatInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && handleChat()} placeholder="Ask to edit your resume..." disabled={isChatLoading} />
                                        <button onClick={handleChat} disabled={isChatLoading || !chatInput.trim()}><Send size={18} /></button>
                                    </div>
                                </div>
                            )}

                            {activeTab === 'templates' && (
                                <div className="templates-panel">
                                    <div className="templates-header">
                                        <h3><Layout size={20} /> PDF Templates</h3>
                                        <p>Choose a template to change how your PDF looks. Click to apply instantly.</p>
                                    </div>
                                    <div className="templates-grid">
                                        {templates.map((t) => (
                                            <button
                                                key={t.id}
                                                className={`template-card ${activeTemplate === t.id ? 'selected' : ''}`}
                                                onClick={() => changeTemplate(t.id)}
                                            >
                                                <div className="template-preview" data-template={t.id}>
                                                    <div className="mock-name"></div>
                                                    <div className="mock-line short"></div>
                                                    <div className="mock-section"></div>
                                                    <div className="mock-line"></div>
                                                    <div className="mock-line"></div>
                                                    <div className="mock-line short"></div>
                                                </div>
                                                <div className="template-info">
                                                    <span className="template-name">{t.name}</span>
                                                    <span className="template-desc">{t.description}</span>
                                                </div>
                                                {activeTemplate === t.id && <span className="template-badge">Active</span>}
                                            </button>
                                        ))}
                                    </div>
                                    {result.pdf_url && (
                                        <div className="template-download">
                                            <a href={`${API}${result.pdf_url}`} target="_blank" className="btn-download">
                                                <Download size={16} /> Download {activeTemplate} PDF
                                            </a>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}

export default App;
