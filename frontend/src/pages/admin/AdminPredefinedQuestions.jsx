// pages/admin/AdminPredefinedQuestions.jsx
import { useState, useEffect } from 'react';
import { Button, Input, Modal } from '../../components/ui';
import api from '../../services/api';

export default function AdminPredefinedQuestions() {
  const [questions, setQuestions] = useState({
    english: [],
    spanish: []
  });
  const [isLoading, setIsLoading] = useState(true);
  const [selectedLanguage, setSelectedLanguage] = useState('english');
  const [showModal, setShowModal] = useState(false);
  const [editingQuestion, setEditingQuestion] = useState(null);
  const [formData, setFormData] = useState({
    question: '',
    category: 'general'
  });

  const categories = [
    { value: 'technical', label: 'Technical Issues' },
    { value: 'scheduling', label: 'Scheduling' },
    { value: 'billing', label: 'Billing & Payments' },
    { value: 'general', label: 'General Questions' }
  ];

  useEffect(() => {
    loadQuestions();
  }, []);

  const loadQuestions = async () => {
    setIsLoading(true);
    try {
      const [englishResponse, spanishResponse] = await Promise.all([
        api.get('/chat/predefined-questions?language=english'),
        api.get('/chat/predefined-questions?language=spanish')
      ]);

      setQuestions({
        english: englishResponse.data.success ? englishResponse.data.questions : [],
        spanish: spanishResponse.data.success ? spanishResponse.data.questions : []
      });
    } catch (error) {
      console.error('Failed to load questions:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddQuestion = () => {
    setEditingQuestion(null);
    setFormData({ question: '', category: 'general' });
    setShowModal(true);
  };

  const handleEditQuestion = (question) => {
    setEditingQuestion(question);
    setFormData({
      question: question.question,
      category: question.category
    });
    setShowModal(true);
  };

  const handleDeleteQuestion = async (questionId) => {
    if (!confirm('Are you sure you want to delete this question?')) return;

    try {
      // In a real implementation, you'd call an API to delete
      // For now, we'll just remove from local state
      const updatedQuestions = { ...questions };
      updatedQuestions[selectedLanguage] = updatedQuestions[selectedLanguage].filter(
        q => q.id !== questionId
      );
      setQuestions(updatedQuestions);
    } catch (error) {
      console.error('Failed to delete question:', error);
    }
  };

  const handleSaveQuestion = async () => {
    if (!formData.question.trim()) return;

    try {
      // In a real implementation, you'd call an API to save
      // For now, we'll just update local state
      const newQuestion = {
        id: editingQuestion?.id || `q_${Date.now()}`,
        question: formData.question,
        category: formData.category
      };

      const updatedQuestions = { ...questions };
      
      if (editingQuestion) {
        // Update existing
        const index = updatedQuestions[selectedLanguage].findIndex(q => q.id === editingQuestion.id);
        if (index !== -1) {
          updatedQuestions[selectedLanguage][index] = newQuestion;
        }
      } else {
        // Add new
        updatedQuestions[selectedLanguage].push(newQuestion);
      }

      setQuestions(updatedQuestions);
      setShowModal(false);
      setFormData({ question: '', category: 'general' });
      setEditingQuestion(null);
    } catch (error) {
      console.error('Failed to save question:', error);
    }
  };

  const getCategoryIcon = (category) => {
    switch (category) {
      case 'technical': return '🔧';
      case 'scheduling': return '📅';
      case 'billing': return '💳';
      default: return '❓';
    }
  };

  const getCategoryLabel = (category) => {
    return categories.find(c => c.value === category)?.label || category;
  };

  const currentQuestions = questions[selectedLanguage] || [];

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Predefined Questions</h1>
        <p className="text-gray-600 mt-2">
          Manage quick questions that users can select to start conversations faster.
        </p>
      </div>

      {/* Language Toggle and Add Button */}
      <div className="flex justify-between items-center mb-6">
        <div className="flex items-center space-x-4">
          <span className="text-sm font-medium text-gray-700">Language:</span>
          <div className="flex rounded-md shadow-sm">
            <button
              onClick={() => setSelectedLanguage('english')}
              className={`px-4 py-2 text-sm font-medium rounded-l-md border ${
                selectedLanguage === 'english'
                  ? 'bg-blue-50 border-blue-500 text-blue-700'
                  : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
              }`}
            >
              🇺🇸 English
            </button>
            <button
              onClick={() => setSelectedLanguage('spanish')}
              className={`px-4 py-2 text-sm font-medium rounded-r-md border-l-0 border ${
                selectedLanguage === 'spanish'
                  ? 'bg-blue-50 border-blue-500 text-blue-700'
                  : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
              }`}
            >
              🇪🇸 Español
            </button>
          </div>
        </div>

        <Button onClick={handleAddQuestion}>
          Add Question
        </Button>
      </div>

      {/* Questions List */}
      <div className="bg-white shadow-sm rounded-lg border overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-2 text-gray-500">Loading questions...</p>
          </div>
        ) : currentQuestions.length === 0 ? (
          <div className="p-8 text-center">
            <div className="text-4xl mb-4">❓</div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              No questions for {selectedLanguage === 'english' ? 'English' : 'Spanish'}
            </h3>
            <p className="text-gray-500 mb-4">
              Add some predefined questions to help users start conversations faster.
            </p>
            <Button onClick={handleAddQuestion}>
              Add First Question
            </Button>
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {currentQuestions.map((question) => (
              <div key={question.id} className="p-6 flex items-center justify-between hover:bg-gray-50">
                <div className="flex items-start space-x-4 flex-1">
                  <div className="text-2xl">
                    {getCategoryIcon(question.category)}
                  </div>
                  <div className="flex-1">
                    <h3 className="text-lg font-medium text-gray-900">
                      {question.question}
                    </h3>
                    <p className="text-sm text-gray-500 mt-1">
                      Category: {getCategoryLabel(question.category)}
                    </p>
                  </div>
                </div>
                
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => handleEditQuestion(question)}
                    className="text-blue-600 hover:text-blue-700 p-2"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                  </button>
                  <button
                    onClick={() => handleDeleteQuestion(question.id)}
                    className="text-red-600 hover:text-red-700 p-2"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Statistics */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-lg shadow-sm border">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Statistics</h3>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-gray-600">English Questions:</span>
              <span className="font-medium">{questions.english.length}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Spanish Questions:</span>
              <span className="font-medium">{questions.spanish.length}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Total Questions:</span>
              <span className="font-medium">{questions.english.length + questions.spanish.length}</span>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-sm border">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Usage Tips</h3>
          <ul className="text-sm text-gray-600 space-y-2">
            <li>• Keep questions short and specific</li>
            <li>• Use emojis to make them more engaging</li>
            <li>• Organize by categories for better UX</li>
            <li>• Update based on common user queries</li>
          </ul>
        </div>
      </div>

      {/* Add/Edit Modal */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title={editingQuestion ? 'Edit Question' : 'Add New Question'}
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Language: {selectedLanguage === 'english' ? '🇺🇸 English' : '🇪🇸 Spanish'}
            </label>
          </div>

          <Input
            label="Question Text"
            value={formData.question}
            onChange={(e) => setFormData({ ...formData, question: e.target.value })}
            placeholder={selectedLanguage === 'english' 
              ? "e.g., 🔊 I can't hear the teacher" 
              : "e.g., 🔊 No escucho al profesor"
            }
          />

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Category
            </label>
            <select
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
              className="w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              {categories.map((category) => (
                <option key={category.value} value={category.value}>
                  {getCategoryIcon(category.value)} {category.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end space-x-3 pt-4">
            <Button
              variant="outline"
              onClick={() => setShowModal(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={handleSaveQuestion}
              disabled={!formData.question.trim()}
            >
              {editingQuestion ? 'Update' : 'Add'} Question
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
