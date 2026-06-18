# backend/app/api/admin.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from app.core.database import get_db
from app.schemas import UserOut
from app.models import User, Post, Guide, Service, Order, Payment
from app.api.deps import check_admin

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])

@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin)
):
    # Dem so luong cac thuc the
    total_users = db.query(User).count()
    total_posts = db.query(Post).filter(Post.status == "published").count()
    total_guides = db.query(Guide).filter(Guide.status == "published").count()
    total_services = db.query(Service).count()
    
    # Don hang & doanh thu
    total_orders = db.query(Order).count()
    
    # Doanh thu tu cac don hang da thanh toan (status = 'paid')
    revenue_query = db.query(func.sum(Order.total_amount)).filter(Order.status == "paid").scalar()
    total_revenue = float(revenue_query) if revenue_query else 0.0
    
    # 5 don hang gan nhat
    recent_orders_db = db.query(Order).order_by(Order.created_at.desc()).limit(5).all()
    recent_orders = []
    for order in recent_orders_db:
        # Lay email cua user chu don hang
        user_email = db.query(User.email).filter(User.id == order.user_id).scalar()
        recent_orders.append({
            "id": order.id,
            "order_code": order.order_code,
            "total_amount": order.total_amount,
            "status": order.status,
            "user_email": user_email or "Unknown",
            "created_at": order.created_at
        })
        
    # 5 giao dich thanh toan gan nhat
    recent_payments_db = db.query(Payment).order_by(Payment.created_at.desc()).limit(5).all()
    recent_payments = []
    for p in recent_payments_db:
        user_email = db.query(User.email).filter(User.id == p.user_id).scalar()
        recent_payments.append({
            "id": p.id,
            "order_id": p.order_id,
            "amount": p.amount,
            "payment_method": p.payment_method,
            "status": p.status,
            "user_email": user_email or "Unknown",
            "created_at": p.created_at
        })
        
    return {
        "total_users": total_users,
        "total_posts": total_posts,
        "total_guides": total_guides,
        "total_services": total_services,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "recent_orders": recent_orders,
        "recent_payments": recent_payments
    }


@router.get("/users", response_model=List[UserOut])
def get_all_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin)
):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}/status", response_model=UserOut)
def update_user_status(
    user_id: int,
    user_status: str,  # active, inactive, banned
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin)
):
    if user_status not in ["active", "inactive", "banned"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trang thai khong hop le."
        )
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Khong tim thay nguoi dung."
        )
        
    # Ngan chan tu khoa tai khoan cua chinh minh
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ban khong the tu khoa tai khoan cua chinh minh."
        )
        
    user.status = user_status
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    role: str,  # user, admin
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin)
):
    if role not in ["user", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vai tro khong hop le."
        )
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Khong tim thay nguoi dung."
        )
        
    # Ngan chan tu ha cap quyen admin cua chinh minh
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ban khong the tu ha cap quyen admin cua chinh minh."
        )
        
    user.role = role
    db.commit()
    db.refresh(user)
    return user
