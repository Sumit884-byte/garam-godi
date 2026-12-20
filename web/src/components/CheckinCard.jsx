import React, { useState } from 'react';
import { evaluateOfflineTriage } from '../offlineTriage';

export default function CheckinCard({ household }) {
    const [answers, setAnswers] = useState({
        feetCold: false,
        feeding: 'well',
        kmcHours: 3.0,
        hardToWake: false,
        chestIndrawing: false
    });
    const [result, setResult] = useState(null);

    const handleEvaluate = (e) => {
        e.preventDefault();
        const triageResult = evaluateOfflineTriage(
            answers,
            household?.birthWeightKg || 2.1,
            true  // Assume coldNight for the current flow
        );
        setResult(triageResult);
    };

    return (
        <div className="p-6 max-w-md mx-auto bg-white rounded-xl shadow-md space-y-4">
            <h2 className="text-xl font-bold text-gray-900">
                <span role="img" aria-label="thermometer">🌡️</span>
                Garam Godi Check-in
            </h2>
            <p className="text-sm text-gray-500">
                Jaanch: {household?.motherName} | Janam vjan: {household?.birthWeightKg} kg
            </p>

            {/* Feet Cold: Icon-based question (Literacy-free) */}
            <div className="border p-4 rounded-lg flex items-center justify-between bg-gray-100">
                <div className="flex items-center">
                    <span className="text-2xl mr-3">❄️✋</span>
                    <p className="font-medium">Bache ke pair thande hain ka?</p>
                </div>
                <input
                    type="checkbox"
                    className="w-6 h-6"
                    checked={answers.feetCold}
                    onChange={(e) => setAnswers({...answers, feetCold: e.target.checked})}
                />
            </div>

            {result ? (
                <div className={`p-4 rounded-lg text-white ${
                    result.level === 'RED' ? 'bg-red-600' :
                    result.level === 'AMBER' ? 'bg-amber-500' :
                    'bg-green-600'
                }`}>
                    <h3 className="text-xl font-black">
                        {result.level === 'RED' && '🔴 RED'}
                        {result.level === 'AMBER' && '🟡 AMBER'}
                        {result.level === 'GREEN' && '🟢 GREEN'}
                    </h3>
                    <ul className="list-disc pl-5 mt-2">
                        {result.guide.map((g, i) => (
                            <li key={i} className="text-white">{g}</li>
                        ))}
                    </ul>

                    <div className="mt-4 flex gap-2">
                        <a
                            href="tel:108"
                            className="flex-1 bg-black text-white text-center py-2 rounded font-bold border border-white flex items-center justify-center"
                        >
                            🚨 108 Call Karein
                        </a>
                        <a
                            href="tel:+918877665544"  // Verified ASHA number
                            className="flex-1 bg-white text-black text-center py-2 rounded font-bold flex items-center justify-center"
                        >
                            📞 ASHA (Rekha) Ko Bullock
                        </a>
                    </div>
                </div>
            ) : (
                <button
                    onClick={handleEvaluate}
                    className="w-full bg-orange-600 text-white p-3 rounded-lg font-bold text-lg hover:bg-orange-700 flex items-center justify-center"
                >
                    {"Status Dekhein"} <span className="ml-2">✅</span>
                </button>
            )}
        </div>
    );
}
