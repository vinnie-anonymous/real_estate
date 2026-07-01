# properties/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib import messages
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Count
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings

from .models import Property, PropertyImage, Agent, Inquiry, Favorite
from .forms import (
    PropertyForm, PropertyImageFormSet, PropertySearchForm,
    InquiryForm, FavoritesForm
)

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def property_list(request):
    """Display all properties with search and pagination"""
    properties = Property.objects.all()
    
    # Search form
    form = PropertySearchForm(request.GET)
    
    if form.is_valid():
        property_type = form.cleaned_data.get('property_type')
        city = form.cleaned_data.get('city')
        min_price = form.cleaned_data.get('min_price')
        max_price = form.cleaned_data.get('max_price')
        bedrooms = form.cleaned_data.get('bedrooms')
        bathrooms = form.cleaned_data.get('bathrooms')
        
        if property_type:
            properties = properties.filter(property_type=property_type)
        if city:
            properties = properties.filter(city__icontains=city)
        if min_price:
            properties = properties.filter(price__gte=min_price)
        if max_price:
            properties = properties.filter(price__lte=max_price)
        if bedrooms:
            properties = properties.filter(bedrooms__gte=bedrooms)
        if bathrooms:
            properties = properties.filter(bathrooms__gte=bathrooms)
    
    # Featured properties (for the top section)
    featured_properties = properties.filter(is_featured=True)[:3]
    
    # Pagination - 12 properties per page
    paginator = Paginator(properties, 12)
    page = request.GET.get('page', 1)  # <--- FIX: default to 1 if not provided
    
    try:
        properties_page = paginator.page(page)
    except PageNotAnInteger:
        properties_page = paginator.page(1)
    except EmptyPage:
        properties_page = paginator.page(paginator.num_pages)
    
    context = {
        'properties': properties_page,
        'featured_properties': featured_properties,
        'form': form,
        'is_search': bool(request.GET)
    }
    return render(request, 'properties/property_list.html', context)

def property_detail(request, pk):
    """Display property detail with inquiry form"""
    property_obj = get_object_or_404(Property, pk=pk)
    property_obj.views += 1
    property_obj.save()
    
    # Get all images for the property
    images = property_obj.images.all()
    
    # Similar properties (same city, different properties)
    similar_properties = Property.objects.filter(
        city=property_obj.city
    ).exclude(pk=property_obj.pk)[:4]
    
    # Inquiry form
    inquiry_form = InquiryForm()
    
    if request.method == 'POST':
        inquiry_form = InquiryForm(request.POST)
        if inquiry_form.is_valid():
            inquiry = inquiry_form.save(commit=False)
            inquiry.property = property_obj
            inquiry.save()
            
            # Send email notification to agent
            agent_email = property_obj.agent.email
            subject = f"New Inquiry for {property_obj.title}"
            message = f"""
            New inquiry from {inquiry.name}
            Email: {inquiry.email}
            Phone: {inquiry.phone}
            Message: {inquiry.message}
            """
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [agent_email])
            
            messages.success(request, f'Your inquiry about {property_obj.title} has been sent!')
            return redirect('properties:property_detail', pk=property_obj.pk)
    
    # Check if property is favorited by the current user
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(
            user=request.user, property=property_obj
        ).exists()
    
    context = {
        'property': property_obj,
        'images': images,
        'similar_properties': similar_properties,
        'inquiry_form': inquiry_form,
        'is_favorited': is_favorited,
    }
    return render(request, 'properties/property_detail.html', context)

@login_required
def toggle_favorite(request):
    """Toggle favorite status for a property"""
    if request.method == 'POST':
        form = FavoritesForm(request.POST)
        if form.is_valid():
            property_id = form.cleaned_data['property_id']
            property_obj = get_object_or_404(Property, pk=property_id)
            
            favorite, created = Favorite.objects.get_or_create(
                user=request.user,
                property=property_obj
            )
            
            if not created:
                favorite.delete()
                messages.info(request, f'Removed {property_obj.title} from favorites')
                return JsonResponse({'status': 'removed'})
            else:
                messages.success(request, f'Added {property_obj.title} to favorites')
                return JsonResponse({'status': 'added'})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def favorite_list(request):
    """Display user's favorite properties"""
    favorites = Favorite.objects.filter(user=request.user).select_related('property')
    
    context = {
        'favorites': favorites,
    }
    return render(request, 'properties/favorite_list.html', context)

def agent_detail(request, pk):
    """Display agent profile with their properties"""
    agent = get_object_or_404(Agent, pk=pk)
    properties = agent.properties.all()
    
    # Pagination for agent's properties
    paginator = Paginator(properties, 6)
    page = request.GET.get('page', 1)  # <--- also fixed here (optional but safe)
    
    try:
        properties_page = paginator.page(page)
    except PageNotAnInteger:
        properties_page = paginator.page(1)
    except EmptyPage:
        properties_page = paginator.page(paginator.num_pages)
    
    context = {
        'agent': agent,
        'properties': properties_page,
    }
    return render(request, 'properties/agent_detail.html', context)

@login_required
def create_property(request):
    """Create a new property with multiple images"""
    if not hasattr(request.user, 'agent_profile'):
        messages.error(request, 'You must be an agent to list properties.')
        return redirect('home')
    
    if request.method == 'POST':
        property_form = PropertyForm(request.POST)
        image_formset = PropertyImageFormSet(request.POST, request.FILES)
        
        if property_form.is_valid():
            property_obj = property_form.save(commit=False)
            property_obj.agent = request.user.agent_profile
            property_obj.save()
            
            # Save images
            image_formset.instance = property_obj
            if image_formset.is_valid():
                image_formset.save()
                messages.success(request, 'Property created successfully!')
                return redirect('property_detail', pk=property_obj.pk)
            else:
                # If images are invalid, delete the property
                property_obj.delete()
                messages.error(request, 'Please add at least one image.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        property_form = PropertyForm()
        image_formset = PropertyImageFormSet()
    
    context = {
        'property_form': property_form,
        'image_formset': image_formset,
    }
    return render(request, 'properties/create_property.html', context)

@login_required
def property_create(request):
    """Wrapper for create_property to maintain URL naming consistency"""
    return create_property(request)