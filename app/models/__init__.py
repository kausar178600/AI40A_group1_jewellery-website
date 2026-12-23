"""Models package exporting BaseModel and all Sprint 1-5 domain models."""

from app.models.activity_log_model import ActivityLogModel
from app.models.address_model import AddressModel
from app.models.base_model import BaseModel
from app.models.booking_model import WeddingBookingModel
from app.models.buyback_model import BuybackModel
from app.models.cart_model import CartModel
from app.models.catalogue_model import (
    CategoryModel,
    CollectionModel,
    MetalPurityModel,
    MetalRateModel,
)
from app.models.cms_model import CmsModel
from app.models.comparison_model import ComparisonModel
from app.models.custom_design_model import CustomDesignModel
from app.models.dashboard_model import DashboardModel
from app.models.delivery_model import DeliveryTrackingModel
from app.models.helpdesk_model import HelpdeskMessageModel, HelpdeskTicketModel
from app.models.inventory_model import InventoryModel
from app.models.manufacturing_model import ManufacturingMilestoneModel
from app.models.negotiation_model import NegotiationMessageModel, NegotiationModel
from app.models.notification_model import EmailOutboxModel, NotificationModel
from app.models.order_model import OrderItemModel, OrderModel
from app.models.product_management_model import ProductManagementModel
from app.models.product_model import PriceComponentModel, ProductImageModel, ProductModel
from app.models.reports_model import ReportsModel
from app.models.return_exchange_model import ReturnExchangeModel
from app.models.review_model import ReviewModel
from app.models.staff_admin_model import StaffAdminModel
from app.models.token_model import EmailVerificationTokenModel, PasswordResetTokenModel
from app.models.user_model import LoginAttemptModel, RoleModel, UserModel
from app.models.wishlist_model import WishlistModel

__all__ = [
    "BaseModel",
    "RoleModel",
    "UserModel",
    "LoginAttemptModel",
    "EmailVerificationTokenModel",
    "PasswordResetTokenModel",
    "AddressModel",
    "NotificationModel",
    "EmailOutboxModel",
    "CategoryModel",
    "CollectionModel",
    "MetalPurityModel",
    "MetalRateModel",
    "ProductModel",
    "ProductImageModel",
    "PriceComponentModel",
    "ActivityLogModel",
    "WishlistModel",
    "ComparisonModel",
    "CartModel",
    "OrderModel",
    "OrderItemModel",
    "NegotiationModel",
    "NegotiationMessageModel",
    "CustomDesignModel",
    "WeddingBookingModel",
    "ManufacturingMilestoneModel",
    "DeliveryTrackingModel",
    "ReturnExchangeModel",
    "BuybackModel",
    "ReviewModel",
    "HelpdeskTicketModel",
    "HelpdeskMessageModel",
    "ProductManagementModel",
    "InventoryModel",
    "StaffAdminModel",
    "DashboardModel",
    "ReportsModel",
    "CmsModel",
]
