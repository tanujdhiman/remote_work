import { useState, useEffect } from 'react';
import { Button, Input, Textarea, Modal } from '../../components/ui';
import api from '../../services/api';

const CategoryBadge = ({ category, color }) => (
    <span 
        className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
        style={{ backgroundColor: color + '20', color: color }}
    >
        {category}
    </span>
);

const StatusBadge = ({ published }) => (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
        published 
            ? 'bg-green-100 text-green-800' 
            : 'bg-gray-100 text-gray-800'
    }`}>
        {published ? 'Published' : 'Draft'}
    </span>
);

const ArticleCard = ({ article, onEdit, onDelete, onTogglePublish }) => (
    <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6 hover:shadow-lg transition-shadow">
        <div className="flex items-start justify-between mb-4">
            <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">{article.title}</h3>
                <p className="text-gray-600 text-sm mb-3 line-clamp-2">{article.content.substring(0, 150)}...</p>
                <div className="flex items-center space-x-2 mb-3">
                    <CategoryBadge category={article.category} color="#3B82F6" />
                    <StatusBadge published={article.published} />
                    {article.featured && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                            Featured
                        </span>
                    )}
                </div>
                <div className="flex items-center space-x-4 text-sm text-gray-500">
                    <span>👁️ {article.views} views</span>
                    <span>👍 {article.upvotes} upvotes</span>
                    <span>👎 {article.downvotes} downvotes</span>
                </div>
            </div>
            <div className="ml-4 flex flex-col space-y-2">
                <Button size="sm" variant="outline" onClick={() => onEdit(article)}>
                    Edit
                </Button>
                <Button 
                    size="sm" 
                    variant="outline" 
                    onClick={() => onTogglePublish(article.id, !article.published)}
                >
                    {article.published ? 'Unpublish' : 'Publish'}
                </Button>
                <Button 
                    size="sm" 
                    variant="outline" 
                    onClick={() => onDelete(article.id)}
                    className="text-red-600 hover:text-red-700 hover:bg-red-50"
                >
                    Delete
                </Button>
            </div>
        </div>
        <div className="text-xs text-gray-400 border-t pt-2">
            Created: {new Date(article.created_at).toLocaleDateString()} • 
            Updated: {new Date(article.updated_at).toLocaleDateString()}
        </div>
    </div>
);

const ArticleForm = ({ article, categories, onSubmit, onCancel }) => {
    const [formData, setFormData] = useState({
        title: article?.title || '',
        content: article?.content || '',
        category: article?.category || '',
        published: article?.published || false,
        featured: article?.featured || false,
        tags: article?.tags?.join(', ') || ''
    });

    const handleSubmit = (e) => {
        e.preventDefault();
        onSubmit({
            ...formData,
            tags: formData.tags.split(',').map(tag => tag.trim()).filter(tag => tag)
        });
    };

    const handleChange = (field, value) => {
        setFormData(prev => ({
            ...prev,
            [field]: value
        }));
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-6">
            <Input
                label="Title"
                value={formData.title}
                onChange={(e) => handleChange('title', e.target.value)}
                required
                placeholder="Enter article title"
            />

            <div className="space-y-2">
                <label className="block text-sm font-medium text-gray-700">Category</label>
                <select
                    value={formData.category}
                    onChange={(e) => handleChange('category', e.target.value)}
                    required
                    className="w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                >
                    <option value="">Select a category</option>
                    {categories.map(cat => (
                        <option key={cat.id} value={cat.name}>{cat.name}</option>
                    ))}
                </select>
            </div>

            <Textarea
                label="Content"
                value={formData.content}
                onChange={(e) => handleChange('content', e.target.value)}
                required
                rows={10}
                placeholder="Write your article content here..."
            />

            <Input
                label="Tags (comma-separated)"
                value={formData.tags}
                onChange={(e) => handleChange('tags', e.target.value)}
                placeholder="tutorial, help, getting-started"
            />

            <div className="flex items-center space-x-6">
                <label className="flex items-center">
                    <input
                        type="checkbox"
                        checked={formData.published}
                        onChange={(e) => handleChange('published', e.target.checked)}
                        className="mr-2"
                    />
                    <span className="text-sm text-gray-700">Published</span>
                </label>

                <label className="flex items-center">
                    <input
                        type="checkbox"
                        checked={formData.featured}
                        onChange={(e) => handleChange('featured', e.target.checked)}
                        className="mr-2"
                    />
                    <span className="text-sm text-gray-700">Featured</span>
                </label>
            </div>

            <div className="flex justify-end space-x-3">
                <Button type="button" variant="outline" onClick={onCancel}>
                    Cancel
                </Button>
                <Button type="submit">
                    {article ? 'Update Article' : 'Create Article'}
                </Button>
            </div>
        </form>
    );
};

const CategoryForm = ({ category, onSubmit, onCancel }) => {
    const [formData, setFormData] = useState({
        name: category?.name || '',
        description: category?.description || '',
        icon: category?.icon || '📁'
    });

    const handleSubmit = (e) => {
        e.preventDefault();
        onSubmit(formData);
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            <Input
                label="Name"
                value={formData.name}
                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                required
                placeholder="Category name"
            />

            <Textarea
                label="Description"
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                rows={3}
                placeholder="Category description"
            />

            <Input
                label="Icon (emoji)"
                value={formData.icon}
                onChange={(e) => setFormData(prev => ({ ...prev, icon: e.target.value }))}
                placeholder="📁"
            />

            <div className="flex justify-end space-x-3">
                <Button type="button" variant="outline" onClick={onCancel}>
                    Cancel
                </Button>
                <Button type="submit">
                    {category ? 'Update Category' : 'Create Category'}
                </Button>
            </div>
        </form>
    );
};

export default function AdminKnowledgeBase() {
    const [articles, setArticles] = useState([]);
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [searchTerm, setSearchTerm] = useState('');
    const [selectedCategory, setSelectedCategory] = useState('all');
    const [showArticleModal, setShowArticleModal] = useState(false);
    const [showCategoryModal, setShowCategoryModal] = useState(false);
    const [editingArticle, setEditingArticle] = useState(null);
    const [editingCategory, setEditingCategory] = useState(null);

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        try {
            setLoading(true);
            const response = await api.get('/admin/knowledge-base/articles');
            if (response.data.success) {
                setArticles(response.data.articles);
                setCategories(response.data.categories);
            } else {
                setError('Failed to load articles');
            }
        } catch (err) {
            console.error('Failed to fetch articles:', err);
            setError('An error occurred while loading articles');
        } finally {
            setLoading(false);
        }
    };

    const handleCreateArticle = async (articleData) => {
        try {
            const response = await api.post('/admin/knowledge-base/articles', articleData);
            if (response.data.success) {
                setArticles([response.data.article, ...articles]);
                setShowArticleModal(false);
                setEditingArticle(null);
            }
        } catch (err) {
            console.error('Failed to create article:', err);
        }
    };

    const handleUpdateArticle = async (articleData) => {
        try {
            const response = await api.put(`/admin/knowledge-base/articles/${editingArticle.id}`, articleData);
            if (response.data.success) {
                setArticles(articles.map(a => 
                    a.id === editingArticle.id ? response.data.article : a
                ));
                setShowArticleModal(false);
                setEditingArticle(null);
            }
        } catch (err) {
            console.error('Failed to update article:', err);
        }
    };

    const handleDeleteArticle = async (articleId) => {
        if (!confirm('Are you sure you want to delete this article?')) return;

        try {
            const response = await api.delete(`/admin/knowledge-base/articles/${articleId}`);
            if (response.data.success) {
                setArticles(articles.filter(a => a.id !== articleId));
            }
        } catch (err) {
            console.error('Failed to delete article:', err);
        }
    };

    const handleTogglePublish = async (articleId, published) => {
        try {
            const response = await api.put(`/admin/knowledge-base/articles/${articleId}`, { published });
            if (response.data.success) {
                setArticles(articles.map(a => 
                    a.id === articleId ? { ...a, published } : a
                ));
            }
        } catch (err) {
            console.error('Failed to update article:', err);
        }
    };

    const handleEditArticle = (article) => {
        setEditingArticle(article);
        setShowArticleModal(true);
    };

    const handleCreateCategory = async (categoryData) => {
        // In a real app, this would make an API call
        const newCategory = {
            id: `cat_${Date.now()}`,
            ...categoryData,
            order: categories.length
        };
        setCategories([...categories, newCategory]);
        setShowCategoryModal(false);
        setEditingCategory(null);
    };

    const filteredArticles = articles.filter(article => {
        const matchesSearch = searchTerm === '' || 
            article.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
            article.content.toLowerCase().includes(searchTerm.toLowerCase());
        
        const matchesCategory = selectedCategory === 'all' || 
            article.category === selectedCategory;
        
        return matchesSearch && matchesCategory;
    });

    const stats = {
        total: articles.length,
        published: articles.filter(a => a.published).length,
        draft: articles.filter(a => !a.published).length,
        featured: articles.filter(a => a.featured).length,
        totalViews: articles.reduce((sum, a) => sum + a.views, 0),
        avgRating: articles.length > 0 ? 
            articles.reduce((sum, a) => sum + (a.upvotes / (a.upvotes + a.downvotes || 1)), 0) / articles.length : 0
    };

    if (loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-20 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="space-y-4">
                        {[...Array(3)].map((_, i) => (
                            <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Error</div>
                    <p className="text-red-600">{error}</p>
                    <button 
                        onClick={fetchData}
                        className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                    >
                        Try Again
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <div className="flex justify-between items-center mb-4">
                    <h1 className="text-3xl font-bold text-gray-900">Knowledge Base</h1>
                    <div className="flex space-x-3">
                        <Button 
                            variant="outline" 
                            onClick={() => setShowCategoryModal(true)}
                        >
                            Manage Categories
                        </Button>
                        <Button 
                            onClick={() => {
                                setEditingArticle(null);
                                setShowArticleModal(true);
                            }}
                        >
                            Create Article
                        </Button>
                    </div>
                </div>

                {/* Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-blue-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Articles</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
                            </div>
                            <div className="text-3xl text-blue-500">📚</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-green-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Published</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.published}</p>
                            </div>
                            <div className="text-3xl text-green-500">✅</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-yellow-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Views</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.totalViews}</p>
                            </div>
                            <div className="text-3xl text-yellow-500">👁️</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-purple-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Featured</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.featured}</p>
                            </div>
                            <div className="text-3xl text-purple-500">⭐</div>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <div className="flex flex-wrap items-center gap-4">
                        <div className="flex-1 min-w-64">
                            <Input
                                placeholder="Search articles..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="w-full"
                            />
                        </div>
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Category:</label>
                            <select
                                value={selectedCategory}
                                onChange={(e) => setSelectedCategory(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Categories</option>
                                {categories.map(cat => (
                                    <option key={cat.id} value={cat.name}>{cat.name}</option>
                                ))}
                            </select>
                        </div>
                        <div className="text-sm text-gray-500">
                            {filteredArticles.length} article{filteredArticles.length !== 1 ? 's' : ''}
                        </div>
                    </div>
                </div>
            </div>

            {/* Articles Grid */}
            <div className="space-y-6">
                {filteredArticles.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">📝</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No articles found</h3>
                        <p className="text-gray-500 mb-4">
                            {searchTerm || selectedCategory !== 'all' 
                                ? "Try adjusting your search or filter criteria." 
                                : "Get started by creating your first article."}
                        </p>
                        {!searchTerm && selectedCategory === 'all' && (
                            <Button 
                                onClick={() => {
                                    setEditingArticle(null);
                                    setShowArticleModal(true);
                                }}
                            >
                                Create First Article
                            </Button>
                        )}
                    </div>
                ) : (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {filteredArticles.map(article => (
                            <ArticleCard
                                key={article.id}
                                article={article}
                                onEdit={handleEditArticle}
                                onDelete={handleDeleteArticle}
                                onTogglePublish={handleTogglePublish}
                            />
                        ))}
                    </div>
                )}
            </div>

            {/* Article Modal */}
            <Modal
                isOpen={showArticleModal}
                onClose={() => {
                    setShowArticleModal(false);
                    setEditingArticle(null);
                }}
                title={editingArticle ? 'Edit Article' : 'Create New Article'}
                size="lg"
            >
                <ArticleForm
                    article={editingArticle}
                    categories={categories}
                    onSubmit={editingArticle ? handleUpdateArticle : handleCreateArticle}
                    onCancel={() => {
                        setShowArticleModal(false);
                        setEditingArticle(null);
                    }}
                />
            </Modal>

            {/* Category Modal */}
            <Modal
                isOpen={showCategoryModal}
                onClose={() => {
                    setShowCategoryModal(false);
                    setEditingCategory(null);
                }}
                title={editingCategory ? 'Edit Category' : 'Create New Category'}
            >
                <CategoryForm
                    category={editingCategory}
                    onSubmit={handleCreateCategory}
                    onCancel={() => {
                        setShowCategoryModal(false);
                        setEditingCategory(null);
                    }}
                />
            </Modal>
        </div>
    );
}
