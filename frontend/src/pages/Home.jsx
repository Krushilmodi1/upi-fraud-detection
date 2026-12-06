import { Link } from 'react-router-dom';

const Home = () => {
    return (
        <div className="min-h-screen bg-gray-950 text-white">
            <div className="max-w-6xl mx-auto px-6 py-20 text-center">
                <div className="text-6xl mb-6">🛡️</div>
                <h1 className="text-5xl font-bold mb-6 text-blue-400">
                    UPI Fraud Detection System
                </h1>
                <p className="text-xl text-gray-400 mb-10 max-w-2xl mx-auto">
                    Explainable AI fraud detection using XGBoost + TreeSHAP (0.9738 ROC-AUC, 0.9526 PR-AUC).
                    Score UPI transactions in real time with instant risk drivers.
                </p>
                <div className="flex flex-wrap gap-4 justify-center mb-16">
                    <Link to="/register"
                        className="bg-blue-600 hover:bg-blue-700 px-8 py-4 rounded-xl text-lg font-semibold transition">
                        Get Started
                    </Link>
                    <Link to="/login"
                        className="border border-blue-600 hover:bg-blue-600 px-8 py-4 rounded-xl text-lg font-semibold transition">
                        Login / 1-Click Demo
                    </Link>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mt-10">
                    {[
                        { icon: '🤖', title: 'Explainable AI', desc: 'XGBoost + TreeSHAP drivers (99.06% precision @ 0.18% FPR)' },
                        { icon: '⚡', title: 'Real-time Detection', desc: 'Sub-second risk scoring & Isolation Forest anomaly check' },
                        { icon: '🚨', title: 'Smart NLP Triage', desc: 'ML complaint intent routing & 1930 cybercrime helpline' }
                    ].map((f, i) => (
                        <div key={i} className="bg-gray-900 rounded-2xl p-8 border border-gray-800">
                            <div className="text-4xl mb-4">{f.icon}</div>
                            <h3 className="text-xl font-semibold mb-2">{f.title}</h3>
                            <p className="text-gray-400">{f.desc}</p>
                        </div>
                    ))}
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-16">
                    {[
                        { val: '0.9738', label: 'ROC-AUC (Unseen Users)' },
                        { val: '0.9526', label: 'PR-AUC' },
                        { val: '92.97%', label: 'F1 Score' },
                        { val: '26,393', label: 'Transactions Trained' }
                    ].map((s, i) => (
                        <div key={i} className="bg-gray-900 rounded-xl p-6 border border-gray-800">
                            <div className="text-3xl font-bold text-blue-400">{s.val}</div>
                            <div className="text-gray-400 mt-1">{s.label}</div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

export default Home;