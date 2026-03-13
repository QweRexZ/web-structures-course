from django.shortcuts import render
from django.http import HttpResponse
from .models import Asset
from .forms import AssetForm
from django.shortcuts import redirect
from django.contrib import messages
import base64
from django.core.files.base import ContentFile  
from django.shortcuts import render, redirect
from django.db.models import Q 
from .models import Asset
from .forms import AssetForm
from django.utils import timezone
from datetime import timedelta 
from django.core.paginator import Paginator

#def home(request):
    #return HttpResponse("<h1>Добро Пожаловать в 3D хранилище</h1><p>Система работает .</p>")

def about(request):
     return render(request, 'gallery/about.html')

def home(request):
    # 1. Получаем параметры из URL
    search_query = request.GET.get('q', '')
    ordering = request.GET.get('ordering', 'new')
    days_filter = request.GET.get('days')
    
    # 2. Базовый запрос
    assets = Asset.objects.all()

    # 3. 🔍 СНАЧАЛА ПОИСК
    if search_query:
        assets = assets.filter(title__icontains=search_query)
    
    # 4. 🔥 ПОТОМ ФИЛЬТРАЦИЯ ПО ДАТЕ
    if days_filter:
        try:
            days = int(days_filter)
            time_threshold = timezone.now() - timedelta(days=days)
            assets = assets.filter(created_at__gte=time_threshold)
        except (ValueError, TypeError):
            pass
    
    # 5. 📊 ПОТОМ СОРТИРОВКА
    if ordering == 'old':
        assets = assets.order_by('created_at')
    elif ordering == 'name':
        assets = assets.order_by('title')
    else:
        assets = assets.order_by('-created_at')
    
    # 6. 📄 И ТОЛЬКО ПОТОМ ПАГИНАЦИЯ!
    paginator = Paginator(assets, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 7. Контекст
    context_data = {
        'page_title': 'Главная Галерея',
        'page_obj': page_obj, 
        'active_days': days_filter,
    }
    
    return render(request, 'gallery/index.html', context_data)

def upload(request):
    if request.method == 'POST':
        form = AssetForm(request.POST, request.FILES)
        if form.is_valid():
            # 1. Создаем объект, но пока НЕ сохраняем в базу (commit=False)
            new_asset = form.save(commit=False)
            
            # 2. Обрабатываем картинку из скрытого поля
            image_data = request.POST.get('image_data')  # Получаем строку Base64
            
            if image_data:
                # формат строки: "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
                # Нам нужно отрезать заголовок "data:image/jpeg;base64,"
                format, imgstr = image_data.split(';base64,')
                ext = format.split('/')[-1]  # получаем "jpeg"
                
                # Декодируем текст в байты
                data = base64.b64decode(imgstr)
                
                # Создаем имя файла (берем имя модели + .jpg)
                file_name = f'{new_asset.title}_thumb.{ext}'
                
                # Сохраняем байты в поле image
                # ContentFile превращает байты в объект, который понимает Django FileField
                new_asset.image.save(file_name, ContentFile(data), save=False)
            
            # 3. Финальное сохранение в БД
            new_asset.save()

            messages.success(request, f'Модель "{new_asset.title}" успешно загружена!')
            
            return redirect('home')
    else:
        form = AssetForm()
    
    return render(request, 'gallery/upload.html', {'form': form})