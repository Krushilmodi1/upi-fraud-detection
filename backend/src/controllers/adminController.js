const axios = require('axios');
const User = require('../models/user');
const Transaction = require('../models/transaction');

const getAllUsers = async (req, res) => {
    try {
        const users = await User.find().select('-password').sort({ createdAt: -1 });
        res.json({ success: true, count: users.length, data: users });
    } catch (error) {
        res.status(500).json({ success: false, error: error.message });
    }
};

const getAllTransactions = async (req, res) => {
    try {
        const page = parseInt(req.query.page) || 1;
        const limit = parseInt(req.query.limit) || 20;
        const skip = (page - 1) * limit;
        const filter = {};
        if (req.query.isFraud !== undefined) {
            filter.isFraud = req.query.isFraud === 'true';
        }
        const transactions = await Transaction.find(filter)
            .populate('userId', 'name email')
            .sort({ createdAt: -1 })
            .skip(skip).limit(limit);
        const total = await Transaction.countDocuments(filter);
        res.json({ success: true, total, page, data: transactions });
    } catch (error) {
        res.status(500).json({ success: false, error: error.message });
    }
};

const deleteUser = async (req, res) => {
    try {
        await User.findByIdAndDelete(req.params.id);
        res.json({ success: true, message: 'User deleted' });
    } catch (error) {
        res.status(500).json({ success: false, error: error.message });
    }
};

const getModelStats = async (req, res) => {
    try {
        if (process.env.ML_API_URL) {
            const response = await axios.get(`${process.env.ML_API_URL}/model-info`, { timeout: 5000 });
            return res.json({
                success: true,
                data: {
                    model: response.data.model_type || 'XGBoost',
                    accuracy: response.data.accuracy,
                    precision: response.data.precision,
                    recall: response.data.recall,
                    f1Score: response.data.f1_score,
                    rocAuc: response.data.roc_auc,
                    prAuc: response.data.pr_auc,
                    featureCount: response.data.feature_count,
                    cv5Fold: response.data.cv_5fold_stratified_group,
                    testMetrics: response.data.test_metrics,
                }
            });
        }
    } catch (error) {
        console.warn('Could not fetch live ML model stats:', error.message);
    }
    res.json({
        success: true,
        data: {
            model: 'XGBoost',
            accuracy: 97.64,
            precision: 99.06,
            recall: 87.59,
            f1Score: 92.97,
            rocAuc: 0.9738,
            prAuc: 0.9526
        }
    });
};

module.exports = { getAllUsers, getAllTransactions, deleteUser, getModelStats };