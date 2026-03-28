from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User, Group
from django.utils.html import format_html
from django.utils import timezone
from .models import Keyword, ContentItem, Flag


# ===========================================================================
# PASSWORD RULES — remove all validators so simple passwords work
# ===========================================================================
from django.contrib.auth.password_validation import (
    UserAttributeSimilarityValidator,
    MinimumLengthValidator,
    CommonPasswordValidator,
    NumericPasswordValidator,
)


# ===========================================================================
# CUSTOM USER ADMIN — friendly, minimal, dark-ready
# ===========================================================================

class FriendlyUserAdmin(BaseUserAdmin):
    list_display  = ["username", "email", "role_badge", "status_badge", "date_joined"]
    list_filter   = ["is_staff", "is_active"]
    search_fields = ["username", "email"]
    ordering      = ["-date_joined"]

    # Slim down the add-user form — only what matters
    add_fieldsets = (
        ("Create user", {
            "classes": ("wide",),
            "fields": ("username", "password1", "password2"),
            "description": "Pick any username and password you like.",
        }),
    )

    fieldsets = (
        ("Account", {"fields": ("username", "password")}),
        ("Details", {"fields": ("first_name", "last_name", "email")}),
        ("Access",  {"fields": ("is_active", "is_staff", "is_superuser")}),
    )

    def role_badge(self, obj):
        if obj.is_superuser:
            return format_html(
                '<span style="background:rgba(16,217,138,0.12);color:#10d98a;'
                'border:1px solid rgba(16,217,138,0.3);padding:2px 10px;'
                'border-radius:20px;font-size:11px;font-weight:600;">Superuser</span>'
            )
        if obj.is_staff:
            return format_html(
                '<span style="background:rgba(59,130,246,0.12);color:#3b82f6;'
                'border:1px solid rgba(59,130,246,0.3);padding:2px 10px;'
                'border-radius:20px;font-size:11px;font-weight:600;">Staff</span>'
            )
        return format_html(
            '<span style="background:rgba(255,255,255,0.05);color:#9590a8;'
            'border:1px solid rgba(255,255,255,0.1);padding:2px 10px;'
            'border-radius:20px;font-size:11px;font-weight:600;">User</span>'
        )
    role_badge.short_description = "Role"

    def status_badge(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="display:inline-flex;align-items:center;gap:5px;'
                'font-size:11px;color:#10d98a;">'
                '<span style="width:6px;height:6px;border-radius:50%;'
                'background:#10d98a;display:inline-block;"></span>Active</span>'
            )
        return format_html(
            '<span style="display:inline-flex;align-items:center;gap:5px;'
            'font-size:11px;color:#e8274b;">'
            '<span style="width:6px;height:6px;border-radius:50%;'
            'background:#e8274b;display:inline-block;"></span>Inactive</span>'
        )
    status_badge.short_description = "Status"


class FriendlyGroupAdmin(admin.ModelAdmin):
    list_display  = ["name", "member_count"]
    search_fields = ["name"]

    def member_count(self, obj):
        count = obj.user_set.count()
        return format_html(
            '<span style="color:#10d98a;font-weight:600;">{}</span> member{}',
            count, "s" if count != 1 else ""
        )
    member_count.short_description = "Members"


# Replace default User and Group admins
admin.site.unregister(User)
admin.site.unregister(Group)
admin.site.register(User, FriendlyUserAdmin)
admin.site.register(Group, FriendlyGroupAdmin)


# ===========================================================================
# KEYWORD ADMIN
# ===========================================================================

@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display  = ["id", "name_display", "created_at", "flag_count"]
    search_fields = ["name"]
    ordering      = ["name"]
    readonly_fields = ["created_at"]

    def name_display(self, obj):
        return format_html(
            '<span style="font-family:\'JetBrains Mono\',monospace;'
            'background:rgba(16,217,138,0.08);color:#10d98a;'
            'border:1px solid rgba(16,217,138,0.2);'
            'padding:2px 10px;border-radius:5px;font-size:12px;">{}</span>',
            obj.name
        )
    name_display.short_description = "Keyword"
    name_display.admin_order_field = "name"

    def flag_count(self, obj):
        count = obj.flags.count()
        color = "#10d98a" if count > 0 else "#6b6880"
        return format_html(
            '<span style="color:{};font-weight:700;font-size:14px;">{}</span>',
            color, count
        )
    flag_count.short_description = "Flags"


# ===========================================================================
# CONTENT ITEM ADMIN
# ===========================================================================

@admin.register(ContentItem)
class ContentItemAdmin(admin.ModelAdmin):
    list_display  = ["id", "title_display", "source_badge", "last_updated", "flag_count"]
    list_filter   = ["source"]
    search_fields = ["title", "body"]
    ordering      = ["-last_updated"]
    readonly_fields = ["imported_at"]

    def title_display(self, obj):
        t = obj.title if len(obj.title) <= 55 else obj.title[:52] + "..."
        return format_html('<span style="color:#f0eefc;font-weight:500;">{}</span>', t)
    title_display.short_description = "Title"
    title_display.admin_order_field = "title"

    def source_badge(self, obj):
        colors = {
            "mock":    ("#9590a8", "rgba(149,144,168,0.1)", "rgba(149,144,168,0.25)"),
            "newsapi": ("#3b82f6", "rgba(59,130,246,0.1)",  "rgba(59,130,246,0.3)"),
            "rss":     ("#f59e0b", "rgba(245,158,11,0.1)",  "rgba(245,158,11,0.3)"),
        }
        c, bg, border = colors.get(obj.source, ("#9590a8", "rgba(149,144,168,0.1)", "rgba(149,144,168,0.25)"))
        return format_html(
            '<span style="color:{};background:{};border:1px solid {};'
            'padding:2px 10px;border-radius:5px;font-size:11px;font-weight:600;">{}</span>',
            c, bg, border, obj.source.upper()
        )
    source_badge.short_description = "Source"
    source_badge.admin_order_field = "source"

    def flag_count(self, obj):
        count = obj.flags.count()
        color = "#e8274b" if count > 2 else "#10d98a" if count > 0 else "#6b6880"
        return format_html('<span style="color:{};font-weight:700;">{}</span>', color, count)
    flag_count.short_description = "Flags"


# ===========================================================================
# FLAG ADMIN
# ===========================================================================

@admin.register(Flag)
class FlagAdmin(admin.ModelAdmin):
    list_display = [
        "id", "keyword_tag", "content_title", "score_bar",
        "status_badge", "suppression_col", "flagged_at",
    ]
    list_filter   = ["status", "keyword", "content_item__source"]
    search_fields = ["keyword__name", "content_item__title"]
    ordering      = ["-score", "-flagged_at"]
    readonly_fields = [
        "keyword", "content_item", "score", "flagged_at",
        "reviewed_at", "suppressed_at_content_version",
        "suppression_explanation",
    ]
    fields = [
        "keyword", "content_item", "score", "status",
        "flagged_at", "reviewed_at",
        "suppressed_at_content_version", "suppression_explanation",
    ]

    def keyword_tag(self, obj):
        return format_html(
            '<span style="font-family:\'JetBrains Mono\',monospace;'
            'background:rgba(16,217,138,0.08);color:#10d98a;'
            'border:1px solid rgba(16,217,138,0.2);'
            'padding:2px 10px;border-radius:5px;font-size:11px;">{}</span>',
            obj.keyword.name
        )
    keyword_tag.short_description = "Keyword"
    keyword_tag.admin_order_field = "keyword__name"

    def content_title(self, obj):
        t = obj.content_item.title
        t = t if len(t) <= 45 else t[:42] + "..."
        return format_html('<span style="color:#f0eefc;">{}</span>', t)
    content_title.short_description = "Content"
    content_title.admin_order_field = "content_item__title"

    def score_bar(self, obj):
        s = int(obj.score)
        if s == 100:
            color, label = "#10d98a", "Exact"
        elif s >= 70:
            color, label = "#f59e0b", "Partial"
        else:
            color, label = "#3b82f6", "Body"
        pct = s
        return format_html(
            '<div style="display:flex;align-items:center;gap:8px;">'
            '<div style="width:70px;height:5px;background:rgba(255,255,255,0.07);border-radius:3px;overflow:hidden;">'
            '<div style="width:{}%;height:100%;background:{};border-radius:3px;"></div>'
            '</div>'
            '<span style="font-family:\'JetBrains Mono\',monospace;font-size:11px;'
            'color:{};font-weight:600;">{}</span>'
            '<span style="font-size:10px;color:#6b6880;">{}</span>'
            '</div>',
            pct, color, color, s, label
        )
    score_bar.short_description = "Score"
    score_bar.admin_order_field = "score"

    def status_badge(self, obj):
        cfg = {
            Flag.STATUS_PENDING:    ("#f59e0b", "rgba(245,158,11,0.1)",  "rgba(245,158,11,0.3)",  "PENDING"),
            Flag.STATUS_RELEVANT:   ("#10d98a", "rgba(16,217,138,0.1)",  "rgba(16,217,138,0.3)",  "RELEVANT"),
            Flag.STATUS_IRRELEVANT: ("#6b6880", "rgba(107,104,128,0.1)", "rgba(107,104,128,0.25)","IRRELEVANT"),
        }
        c, bg, border, label = cfg.get(obj.status, ("#9590a8","rgba(149,144,168,0.1)","rgba(149,144,168,0.25)","UNKNOWN"))
        return format_html(
            '<span style="color:{};background:{};border:1px solid {};'
            'padding:3px 10px;border-radius:20px;font-size:10px;font-weight:700;letter-spacing:0.5px;">{}</span>',
            c, bg, border, label
        )
    status_badge.short_description = "Status"
    status_badge.admin_order_field = "status"

    def suppression_col(self, obj):
        if obj.status != Flag.STATUS_IRRELEVANT:
            return format_html('<span style="color:#3a3848;">—</span>')
        from .services import is_suppressed
        if is_suppressed(obj):
            return format_html(
                '<span style="color:#6b6880;background:rgba(107,104,128,0.1);'
                'border:1px solid rgba(107,104,128,0.2);'
                'padding:2px 8px;border-radius:5px;font-size:10px;font-weight:600;">HELD</span>'
            )
        return format_html(
            '<span style="color:#10d98a;background:rgba(16,217,138,0.1);'
            'border:1px solid rgba(16,217,138,0.25);'
            'padding:2px 8px;border-radius:5px;font-size:10px;font-weight:600;">RESURFACED</span>'
        )
    suppression_col.short_description = "Suppression"

    def suppression_explanation(self, obj):
        if obj.status != Flag.STATUS_IRRELEVANT:
            return "Not applicable — flag has not been marked irrelevant."
        if not obj.suppressed_at_content_version:
            return "Marked irrelevant but no content version was recorded."
        from .services import is_suppressed
        if is_suppressed(obj):
            return (
                f"Held. Content unchanged since reviewer dismissed this flag "
                f"(content last_updated: {obj.content_item.last_updated:%Y-%m-%d %H:%M}, "
                f"dismissed at: {obj.suppressed_at_content_version:%Y-%m-%d %H:%M})."
            )
        return (
            f"Suppression lifted — content was updated after dismissal. "
            f"This flag will reappear on next scan."
        )
    suppression_explanation.short_description = "Suppression detail"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("keyword", "content_item")


# ===========================================================================
# ADMIN SITE CUSTOMISATION
# ===========================================================================
admin.site.site_header  = "Content Monitor"
admin.site.site_title   = "Content Monitor"
admin.site.index_title  = "Dashboard"