from fastapi import Depends, APIRouter, status, HTTPException, responses
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .. import database, models, utils, schemas, oauth2

router = APIRouter(
    tags=["Votes"]
)

@router.post("/vote", status_code=status.HTTP_201_CREATED)
async def vote(vote: schemas.Vote, db: AsyncSession = Depends(database.get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    post_query = select(models.Post).where(models.Post.id == vote.post_id)
    post_result = await db.execute(post_query)
    post = post_result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Post with id {vote.post_id} does not exist"
        )
    
    vote_query = select(models.Vote).where(
        models.Vote.post_id == vote.post_id,
        models.Vote.user_id == current_user.id
    )
    vote_result = await db.execute(vote_query)
    found_vote = vote_result.scalar_one_or_none()

    if vote.dir == 1:
        if found_vote:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"User {current_user.id} has already voted on post {vote.post_id}"
            )
        
        new_vote = models.Vote(post_id = vote.post_id, user_id = current_user.id)
        db.add(new_vote)
        await db.commit()

        return {"Message": "Successfully added vote"}
    
    else:
        if not found_vote:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vote does not exist"
            )
        
        await db.delete(found_vote)
        await db.commit()

        return {"message": "successfully deleted vote"}