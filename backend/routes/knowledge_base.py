#type: ignore
from flask import Blueprint, request, jsonify, current_app, session

kb_bp = Blueprint('knowledge_base', __name__)

@kb_bp.route('/articles')
def get_articles():
    """Get all published articles or search results."""
    data_manager = current_app.data_manager
    search_query = request.args.get('q', '').strip()
    
    if search_query:
        articles = data_manager.search_articles(search_query)
    else:
        articles = data_manager.get_published_articles()
        
    return jsonify({'success': True, 'articles': articles})

@kb_bp.route('/articles/<article_id>')
def get_article_detail(article_id):
    """Get a single article's details."""
    data_manager = current_app.data_manager
    article = data_manager.get_article_by_id(article_id)
    if not article or (not article.get('published') and 'admin' not in session):
        return jsonify({'success': False, 'error': 'Article not found'}), 404
            
    return jsonify({'success': True, 'article': article})

@kb_bp.route('/categories')
def get_categories():
    """Get all article categories."""
    data_manager = current_app.data_manager
    categories = data_manager.get_article_categories()
    return jsonify({'success': True, 'categories': categories})
