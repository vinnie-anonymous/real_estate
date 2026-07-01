# properties/admin.py
from django.contrib import admin
from .models import Agent
from django.utils.html import format_html
from .models import Property, PropertyImage, Agent, Inquiry, Favorite

# Inline for Property Images
class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 3
    fields = ('image', 'caption', 'is_primary')
    max_num = 10
    readonly_fields = ('uploaded_at',)
    
    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        return formset

@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'price', 'property_type', 'bedrooms', 'is_featured', 'agent', 'created_at', 'image_preview')
    list_filter = ('property_type', 'city', 'bedrooms', 'is_featured', 'created_at')
    search_fields = ('title', 'description', 'address', 'city', 'agent__name')
    list_editable = ('is_featured', 'price')
    list_per_page = 25
    date_hierarchy = 'created_at'
    inlines = [PropertyImageInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'property_type', 'agent')
        }),
        ('Details', {
            'fields': ('price', 'bedrooms', 'bathrooms', 'square_feet', 'city', 'address')
        }),
        ('Features', {
            'fields': ('is_featured',)
        }),
    )
    
    def image_preview(self, obj):
        if obj.images.exists():
            first_image = obj.images.first()
            if first_image.image:
                return format_html('<img src="{}" width="50" height="50" style="object-fit:cover;border-radius:4px;" />', first_image.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    actions = ['mark_as_featured', 'unmark_as_featured']
    
    def mark_as_featured(self, request, queryset):
        queryset.update(is_featured=True)
    mark_as_featured.short_description = "Mark selected properties as featured"
    
    def unmark_as_featured(self, request, queryset):
        queryset.update(is_featured=False)
    unmark_as_featured.short_description = "Unmark selected properties as featured"

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'property_count', 'created_at')
    search_fields = ('name', 'email', 'phone')
    list_filter = ('created_at',)
    readonly_fields = ('user',)
    fields = ('user', 'name', 'photo', 'email', 'phone', 'bio')

    def save_model(self, request, obj, form, change):
        if not obj.pk:  # only on creation
            obj.user = request.user
        super().save_model(request, obj, form, change)


    def property_count(self, obj):
        return obj.properties.count()
    property_count.short_description = 'Properties'

@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'property', 'email', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at', 'property')
    search_fields = ('name', 'email', 'message')
    actions = ['mark_as_read']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "Mark selected inquiries as read"

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'property', 'added_at')
    list_filter = ('added_at',)
    search_fields = ('user__username', 'property__title')

@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ('property', 'is_primary', 'uploaded_at')
    list_filter = ('is_primary', 'uploaded_at')
    search_fields = ('property__title', 'caption')