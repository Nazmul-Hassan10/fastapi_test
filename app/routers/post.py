from fastapi import Depends, APIRouter, status, HTTPException, Response
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from .. import models, schemas, oauth2
from ..database import get_db
from ..models import Post
from ..schemas import PostCreate, PostResponse,PostUpdate, PostVoteResponse

router = APIRouter(
    tags=["Posts"]
)

@router.get('/', response_model=list[PostVoteResponse])
async def get_post(db: AsyncSession = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user), limit: int = 2, skip: int = 0, search: str = ""):
    # query = (select(models.Post)
    #         .filter(models.Post.title.contains(search))
    #         .options(selectinload(models.Post.owner))
    #         .limit(limit)
    #         .offset(skip)
    #     )

    query = (select(models.Post, func.count(models.Vote.post_id).label("votes"))
                    .join(models.Vote, models.Vote.post_id == models.Post.id, isouter=True)
                    .group_by(models.Post.id)
                    .filter(models.Post.title.contains(search))
                    .options(selectinload(models.Post.owner))
                    .limit(limit)
                    .offset(skip)
    )

    result = await db.execute(query)
    posts = result.all()

    return posts


@router.post('/posts', status_code=status.HTTP_201_CREATED, response_model=PostResponse)
async def create_post(post: PostCreate, db: AsyncSession = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    # 1. CONVERT: Pydantic Model -> SQLAlchemy Model
    # We use **post.model_dump() to unpack the dictionary. 
    # It's the same as saying: title=post.title, content=post.content, etc.
    new_post = models.Post(owner_id = current_user.id, **post.model_dump())

    # 2. ADD: Add the new object to the session (The Car)
    db.add(new_post)

    # 3. COMMIT: Push the car into the garage (Save to DB)
    await db.commit()

    # 4. REFRESH: Retrieve the new ID and Created_At
    # Since the DB created the ID, our 'new_post' object doesn't know it yet.
    # .refresh() effectively does: "SELECT * FROM posts WHERE id = (last_inserted_id)"
    await db.refresh(new_post)

    return new_post


@router.get('/post/{id}', response_model=PostVoteResponse)
async def get_post_by_id(id: int, db: AsyncSession = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    # query = select(models.Post).where(models.Post.id == id)
    query = (select(models.Post, func.count(models.Vote.post_id).label("votes"))
                    .where(models.Post.id == id)
                    .join(models.Vote, models.Vote.post_id == models.Post.id, isouter=True)
                    .group_by(models.Post.id)
                    .options(selectinload(models.Post.owner))
    )

    result = await db.execute(query)
    post = result.first()

    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Post with id {id} not found"
        )
    
    return post


@router.delete('/post/{id}', response_model=PostResponse)
async def delete_post(id: int, db: AsyncSession = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    query = select(models.Post).where(models.Post.id == id)

    result = await db.execute(query)
    post_to_delete = result.scalar_one_or_none()

    if post_to_delete is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    if post_to_delete.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to perform requested action")

    await db.delete(post_to_delete)
    await db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put('/post/{id}', response_model=PostResponse)
async def update_post(id: int, post: PostUpdate, db: AsyncSession = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    query = select(models.Post).where(models.Post.id == id)

    result = await db.execute(query)
    post_to_update = result.scalar_one_or_none()

    if post_to_update is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with id {id} not found"
        )
    
    if post_to_update.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to perform requested action")

    update_data = post.model_dump()

    for key, value in update_data.items():
        setattr(post_to_update, key, value)

    await db.commit()
    await db.refresh(post_to_update)

    return post_to_update
