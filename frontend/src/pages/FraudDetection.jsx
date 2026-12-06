import { useState } from 'react';
import API from '../api/axios';
import RiskBadge from '../components/RiskBadge';
import toast from 'react-hot-toast';

const INITIAL_FORM = {
    amount: '',
    transaction_type: 0,
    pin_entry_method: 0,
    session_duration: 45,
    authentication_attempt_count: 1,
    hour_of_day: 14,
    is_night: 0,
    is_weekend: 0,
    transaction_velocity: 0,
    failed_transaction_count: 0,
    amount_vs_sender_history: 1.0,
};

const FraudDetection = () => {
    const [form, setForm] = useState(INITIAL_FORM);
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);

    const loadPreset = (preset) => {
        if (preset === 'safe') {
            setForm({
                amount: '1250',
                transaction_type: 0,
                pin_entry_method: 0,
                session_duration: 42,
                authentication_attempt_count: 1,
                hour_of_day: 14,
                is_night: 0,
                is_weekend: 0,
                transaction_velocity: 0,
                failed_transaction_count: 0,
                amount_vs_sender_history: 0.8,
            });
        } else {
            setForm({
                amount: '42000',
                transaction_type: 1,
                pin_entry_method: 1,
                session_duration: 12,
                authentication_attempt_count: 4,
                hour_of_day: 2,
                is_night: 1,
                is_weekend: 1,
                transaction_velocity: 4,
                failed_transaction_count: 2,
                amount_vs_sender_history: 9.5,
            });
        }
    };

    const handleHourChange = (value) => {
        const hour = Number.isNaN(parseInt(value, 10)) ? 12 : Math.max(0, Math.min(23, parseInt(value, 10)));
        setForm((prev) => ({
            ...prev,
            hour_of_day: hour,
            is_night: hour >= 22 || hour <= 5 ? 1 : 0,
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            const payload = {
                ...form,
                amount: parseFloat(form.amount),
                transaction_type: parseInt(form.transaction_type, 10),
                pin_entry_method: parseInt(form.pin_entry_method, 10),
                session_duration: parseFloat(form.session_duration) || 0,
                authentication_attempt_count: parseInt(form.authentication_attempt_count, 10) || 1,
                hour_of_day: parseInt(form.hour_of_day, 10) || 0,
                transaction_velocity: parseFloat(form.transaction_velocity) || 0,
                failed_transaction_count: parseFloat(form.failed_transaction_count) || 0,
                amount_vs_sender_history: parseFloat(form.amount_vs_sender_history) || 1.0,
            };
            const res = await API.post('/transactions/analyze', payload);
            setResult(res.data.data.mlResult);
            toast.success('Transaction analyzed!');
        } catch (err) {
            toast.error(err.response?.data?.error || 'Analysis failed');
        } finally {
            setLoading(false);
        }
    };

    const decisionStyle = (decision) => {
        if (decision === 'BLOCK') return 'bg-red-900/70 border border-red-600 text-red-200';
        if (decision === 'FLAG_REVIEW') return 'bg-yellow-900/60 border border-yellow-600 text-yellow-200';
        return 'bg-green-900/60 border border-green-600 text-green-200';
    };

    return (
        <div className="min-h-screen bg-gray-950 text-white px-6 py-10">
            <div className="max-w-5xl mx-auto">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
                    <div>
                        <h1 className="text-4xl font-bold mb-2 text-blue-400">🔍 Real-Time Fraud Detection</h1>
                        <p className="text-gray-400">XGBoost risk engine with TreeSHAP feature explainability</p>
                    </div>
                    <div className="flex gap-2">
                        <button
                            type="button"
                            onClick={() => loadPreset('safe')}
                            className="px-3 py-2 text-xs font-semibold rounded-lg bg-green-900/50 border border-green-700 text-green-300 hover:bg-green-800/60 transition"
                        >
                            Load Safe Sample
                        </button>
                        <button
                            type="button"
                            onClick={() => loadPreset('fraud')}
                            className="px-3 py-2 text-xs font-semibold rounded-lg bg-red-900/50 border border-red-700 text-red-300 hover:bg-red-800/60 transition"
                        >
                            Load High-Risk Sample
                        </button>
                    </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                    <form onSubmit={handleSubmit} className="bg-gray-900 rounded-2xl p-6 border border-gray-800 space-y-4">
                        <div>
                            <label className="text-gray-300 text-sm mb-1 block">Transaction Amount (₹)</label>
                            <input
                                type="number"
                                min="1"
                                step="any"
                                placeholder="e.g. 5000"
                                value={form.amount}
                                onChange={(e) => setForm({ ...form, amount: e.target.value })}
                                className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                required
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Transaction Type</label>
                                <select
                                    value={form.transaction_type}
                                    onChange={(e) => setForm({ ...form, transaction_type: parseInt(e.target.value, 10) })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                >
                                    <option value={0}>Direct Payment</option>
                                    <option value={1}>Collection Request</option>
                                </select>
                            </div>
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">PIN Entry Method</label>
                                <select
                                    value={form.pin_entry_method}
                                    onChange={(e) => setForm({ ...form, pin_entry_method: parseInt(e.target.value, 10) })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                >
                                    <option value={0}>Manual Entry</option>
                                    <option value={1}>Pasted</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Hour of Day (0-23)</label>
                                <input
                                    type="number"
                                    min="0"
                                    max="23"
                                    value={form.hour_of_day}
                                    onChange={(e) => handleHourChange(e.target.value)}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                />
                            </div>
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Auth Attempts</label>
                                <input
                                    type="number"
                                    min="1"
                                    max="10"
                                    value={form.authentication_attempt_count}
                                    onChange={(e) => setForm({ ...form, authentication_attempt_count: parseInt(e.target.value, 10) || 1 })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                />
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4">
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Tx Velocity</label>
                                <input
                                    type="number"
                                    min="0"
                                    max="20"
                                    value={form.transaction_velocity}
                                    onChange={(e) => setForm({ ...form, transaction_velocity: parseInt(e.target.value, 10) || 0 })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                />
                            </div>
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Failed Txs</label>
                                <input
                                    type="number"
                                    min="0"
                                    max="10"
                                    value={form.failed_transaction_count}
                                    onChange={(e) => setForm({ ...form, failed_transaction_count: parseInt(e.target.value, 10) || 0 })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                />
                            </div>
                            <div>
                                <label className="text-gray-300 text-sm mb-1 block">Amt / User Avg</label>
                                <input
                                    type="number"
                                    min="0"
                                    step="0.1"
                                    value={form.amount_vs_sender_history}
                                    onChange={(e) => setForm({ ...form, amount_vs_sender_history: parseFloat(e.target.value) || 1.0 })}
                                    className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                                />
                            </div>
                        </div>

                        <div>
                            <label className="text-gray-300 text-sm mb-1 block">Session Duration (seconds)</label>
                            <input
                                type="number"
                                min="0"
                                value={form.session_duration}
                                onChange={(e) => setForm({ ...form, session_duration: parseFloat(e.target.value) || 0 })}
                                className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
                            />
                        </div>

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-blue-600 hover:bg-blue-700 py-3 rounded-lg font-semibold transition disabled:opacity-50"
                        >
                            {loading ? '🔄 Analyzing...' : '🔍 Analyze Transaction'}
                        </button>
                    </form>

                    {result && (
                        <div className="bg-gray-900 rounded-2xl p-6 border border-gray-800 space-y-6">
                            <div className="flex items-center justify-between">
                                <h2 className="text-xl font-bold">Analysis Result</h2>
                                {result.latency_ms !== undefined && (
                                    <span className="text-xs px-2.5 py-1 rounded-full bg-gray-800 text-gray-300 border border-gray-700">
                                        ⚡ {result.latency_ms} ms
                                    </span>
                                )}
                            </div>

                            <div className={`rounded-xl p-5 text-center ${decisionStyle(result.decision || (result.is_fraud ? 'BLOCK' : 'ALLOW'))}`}>
                                <div className="text-4xl mb-2">
                                    {result.decision === 'BLOCK' || result.is_fraud ? '🚨' : result.decision === 'FLAG_REVIEW' ? '⚠️' : '✅'}
                                </div>
                                <div className="text-2xl font-bold">
                                    {result.decision || (result.is_fraud ? 'BLOCK' : 'ALLOW')}
                                </div>
                                <div className="text-xs opacity-80 mt-1">
                                    Threshold: {((result.threshold_used ?? 0.5) * 100).toFixed(0)}%
                                    {result.anomaly_score !== null && result.anomaly_score !== undefined
                                        ? ` · Isolation Forest Anomaly: ${result.anomaly_score}`
                                        : ''}
                                </div>
                            </div>

                            <div className="grid grid-cols-3 gap-4">
                                <div className="bg-gray-800 rounded-xl p-4 text-center">
                                    <div className="text-2xl font-bold text-blue-400">{result.risk_score}</div>
                                    <div className="text-gray-400 text-sm">Risk Score</div>
                                </div>
                                <div className="bg-gray-800 rounded-xl p-4 text-center">
                                    <div className="text-2xl font-bold text-yellow-400">
                                        {(result.fraud_probability * 100).toFixed(1)}%
                                    </div>
                                    <div className="text-gray-400 text-sm">Probability</div>
                                </div>
                                <div className="bg-gray-800 rounded-xl p-4 text-center">
                                    <RiskBadge tier={result.risk_tier} />
                                    <div className="text-gray-400 text-sm mt-1">Risk Tier</div>
                                </div>
                            </div>

                            {Array.isArray(result.top_reasons) && result.top_reasons.length > 0 && (
                                <div>
                                    <h3 className="font-semibold mb-3 text-blue-300">🧠 Top Risk Drivers (TreeSHAP)</h3>
                                    <div className="space-y-2">
                                        {result.top_reasons.map((reason, idx) => {
                                            const increases = reason.direction === 'increases_risk';
                                            return (
                                                <div
                                                    key={idx}
                                                    className="flex items-center justify-between bg-gray-800/80 border border-gray-700/70 rounded-lg px-3 py-2 text-sm"
                                                >
                                                    <span className="text-gray-200">{reason.label}</span>
                                                    <span
                                                        className={`font-mono text-xs px-2 py-0.5 rounded ${
                                                            increases
                                                                ? 'bg-red-900/60 text-red-300'
                                                                : 'bg-green-900/60 text-green-300'
                                                        }`}
                                                    >
                                                        {increases ? '+' : ''}
                                                        {reason.shap_impact} log-odds
                                                    </span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>
                            )}

                            {Array.isArray(result.recommendations) && result.recommendations.length > 0 && (
                                <div>
                                    <h3 className="font-semibold mb-2 text-gray-200">🛡️ Recommended Actions</h3>
                                    <ul className="space-y-1.5">
                                        {result.recommendations.map((r, i) => (
                                            <li key={i} className="flex gap-2 text-sm text-gray-300">
                                                <span className="text-blue-400 font-bold">{i + 1}.</span> {r}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default FraudDetection;
