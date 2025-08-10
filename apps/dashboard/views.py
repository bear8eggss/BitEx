"""
Dashboard views for BitEx application.
"""
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from datetime import timedelta
import json

from apps.core.models import MarketAlert, DecisionRecord, UserProfile
from apps.market.models import MarketData, TechnicalIndicator
from apps.trading.models import PaperTrade


@login_required
def dashboard_home(request):
    """
    Main dashboard view.
    """
    # Get recent alerts
    recent_alerts = MarketAlert.objects.filter(
        user=request.user,
        created_at__gte=timezone.now() - timedelta(days=7)
    ).order_by('-created_at')[:5]
    
    # Get pending decisions
    pending_decisions = DecisionRecord.objects.filter(
        user=request.user,
        status='pending_confirmation'
    ).order_by('-created_at')[:5]
    
    # Get recent trades
    recent_trades = PaperTrade.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    # Calculate summary stats
    total_trades = PaperTrade.objects.filter(user=request.user).count()
    winning_trades = PaperTrade.objects.filter(
        user=request.user, 
        status='closed', 
        realized_pnl__gt=0
    ).count()
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    # Get market overview
    market_overview = get_market_overview()
    
    context = {
        'recent_alerts': recent_alerts,
        'pending_decisions': pending_decisions,
        'recent_trades': recent_trades,
        'total_trades': total_trades,
        'win_rate': win_rate,
        'market_overview': market_overview,
    }
    
    return render(request, 'dashboard/home.html', context)


@login_required
def alerts_list(request):
    """
    List all market alerts.
    """
    alerts = MarketAlert.objects.filter(user=request.user).order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        alerts = alerts.filter(status=status)
    
    # Filter by symbol
    symbol = request.GET.get('symbol')
    if symbol:
        alerts = alerts.filter(symbol__symbol=symbol)
    
    # Pagination
    paginator = Paginator(alerts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_status': status,
        'current_symbol': symbol,
    }
    
    return render(request, 'dashboard/alerts.html', context)


@login_required
def decisions_list(request):
    """
    List all trading decisions.
    """
    decisions = DecisionRecord.objects.filter(user=request.user).order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        decisions = decisions.filter(status=status)
    
    # Pagination
    paginator = Paginator(decisions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_status': status,
    }
    
    return render(request, 'dashboard/decisions.html', context)


@login_required
def decision_detail(request, decision_id):
    """
    View decision details and allow confirmation.
    """
    decision = get_object_or_404(
        DecisionRecord,
        id=decision_id,
        user=request.user
    )
    
    # Check if decision is expired
    if decision.is_expired():
        decision.status = 'expired'
        decision.save()
    
    context = {
        'decision': decision,
        'market_data': decision.market_data,
        'llm_advice': decision.llm_advice,
    }
    
    return render(request, 'dashboard/decision_detail.html', context)


@login_required
def confirm_decision(request, decision_id):
    """
    Confirm or reject a trading decision.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    decision = get_object_or_404(
        DecisionRecord,
        id=decision_id,
        user=request.user,
        status='pending_confirmation'
    )
    
    try:
        action = request.POST.get('action')
        user_notes = request.POST.get('notes', '')
        
        if action == 'accept':
            # Create paper trade
            from apps.trading.services import create_paper_trade_from_decision
            paper_trade = create_paper_trade_from_decision(decision)
            
            decision.status = 'confirmed_accepted'
            decision.user_action = 'accepted'
            decision.user_notes = user_notes
            decision.confirmed_at = timezone.now()
            decision.save()
            
            return JsonResponse({
                'status': 'success',
                'message': '决策已接受，模拟交易已创建',
                'paper_trade_id': str(paper_trade.id)
            })
            
        elif action == 'reject':
            decision.status = 'confirmed_rejected'
            decision.user_action = 'rejected'
            decision.user_notes = user_notes
            decision.confirmed_at = timezone.now()
            decision.save()
            
            return JsonResponse({
                'status': 'success',
                'message': '决策已拒绝'
            })
            
        elif action == 'modify':
            # Handle modified parameters
            modified_params_json = request.POST.get('modified_params')
            if modified_params_json:
                modified_params = json.loads(modified_params_json)
                
                # Create modified paper trade
                paper_trade = create_paper_trade_from_decision(decision, modified_params)
                
                decision.status = 'confirmed_modified'
                decision.user_action = 'modified'
                decision.modified_params = modified_params
                decision.user_notes = user_notes
                decision.confirmed_at = timezone.now()
                decision.save()
                
                return JsonResponse({
                    'status': 'success',
                    'message': '决策已修改并创建模拟交易',
                    'paper_trade_id': str(paper_trade.id)
                })
        
        return JsonResponse({'error': 'Invalid action'}, status=400)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def market_data_api(request):
    """
    API endpoint for real-time market data.
    """
    from apps.core.models import TradingSymbol
    
    symbols = TradingSymbol.objects.filter(is_active=True)[:10]
    market_data = []
    
    for symbol in symbols:
        latest_data = MarketData.objects.filter(symbol=symbol).order_by('-timestamp').first()
        if latest_data:
            market_data.append({
                'symbol': symbol.symbol,
                'price': float(latest_data.price),
                'change_24h': float(latest_data.change_24h),
                'volume_24h': float(latest_data.volume_24h),
                'timestamp': latest_data.timestamp.isoformat()
            })
    
    return JsonResponse({'data': market_data})


@login_required
def settings_view(request):
    """
    User settings and preferences.
    """
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update user preferences
        user_profile.risk_tolerance = request.POST.get('risk_tolerance', 'medium')
        user_profile.default_position_size = request.POST.get('default_position_size', 2.0)
        user_profile.email_notifications = request.POST.get('email_notifications') == 'on'
        user_profile.web_notifications = request.POST.get('web_notifications') == 'on'
        user_profile.save()
        
        return JsonResponse({'status': 'success', 'message': '设置已保存'})
    
    context = {
        'user_profile': user_profile,
    }
    
    return render(request, 'dashboard/settings.html', context)


def get_market_overview():
    """
    Get market overview data.
    """
    try:
        from apps.core.models import TradingSymbol
        
        # Get top symbols by volume
        symbols = TradingSymbol.objects.filter(is_active=True)[:5]
        overview = []
        
        for symbol in symbols:
            latest_data = MarketData.objects.filter(symbol=symbol).order_by('-timestamp').first()
            if latest_data:
                overview.append({
                    'symbol': symbol.symbol,
                    'price': float(latest_data.price),
                    'change_24h': float(latest_data.change_24h),
                })
        
        return overview
        
    except Exception:
        return []