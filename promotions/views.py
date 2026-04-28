from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
import aiohttp
import asyncio
from django.contrib import messages
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache

# Create your views here.

class Promotions(View, UserObjectMixins):
    async def get(self, request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            full_Name = await sync_to_async(request.session.__getitem__)('full_name')
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')
            ctx = {}
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(self.simple_one_filtered_data(session, '/QyEmployeePromotions', 'EmployeeNo', 'eq', empNo))
                task_get_company_jobs = asyncio.ensure_future(self.simple_fetch_data(session, "/QyCompanyJobs"))

                advances_response = await asyncio.gather(task_get_advances)
                jobs_response = await asyncio.gather(task_get_company_jobs)

                new_promotions = [x for x in advances_response[0] if x['Status'] == "New"]
                pending_promotions = [x for x in advances_response[0] if x['Status'] == "Pending Approval"]
                released = [x for x in advances_response[0] if x['Status'] == "Approved"]
                company_jobs = [x for x in jobs_response[0]]
                ctx = {
                    "new_promotions": new_promotions,
                    "pending_promotions": pending_promotions,
                    "released": released,
                    "full": full_Name,
                    "company_jobs": company_jobs,
                    "encoded_string":encoded_string,
                    "image_format":image_format
                }  
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, 'promotions.html', ctx)
        
    async def post(self, request):

        try:
            desiredPosition = request.POST.get("desiredPosition")
            async with aiohttp.ClientSession() as session:
                task_get_jobs = asyncio.ensure_future(self.simple_one_filtered_data(session, "/QyCompanyJobs", "Job_ID", "eq", desiredPosition))
                jobs_response = await asyncio.gather(task_get_jobs)
                job = [x for x in jobs_response[0]]
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            User_ID = await sync_to_async(request.session.__getitem__)('User_ID')
            docNo = request.POST.get("docNo")
            newJobGroup = request.POST.get("newJobGroup")
            newJobGroupPointer = request.POST.get("newJobGroupPointer")
            promotionReason = request.POST.get("promotionReason")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(soap_headers, "FnEmployeePromotionRequest", 
                docNo,
                empNo,
                desiredPosition,
                newJobGroup,
                newJobGroupPointer,
                promotionReason,
                User_ID,
                myAction
            )
            if response != "" and response != None and response != "0":
                messages.success(request, "added successfully")
                return redirect("promotionDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("promotions")
        except Exception as e:
            logging.exception(e)
            return redirect("promotions")

class PromotionDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)('full_name')
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(self.simple_one_filtered_data(session, 
                                                                                        "/QyEmployeePromotions",
                                                                                        "No","eq", pk))
                task_get_approvers = asyncio.ensure_future(self.simple_one_filtered_data(session, 
                                                                                         "/QyApprovalEntries",
                                                                                         "Document_No_", "eq", pk))
                response = await asyncio.gather(task_get_advances,task_get_approvers)
                Approvers = [x for x in response[1]]
                advances = [x for x in response[0]]
               
                ctx = {
                    "res": advances[0],
                    "full": full_Name,
                    'Approvers':Approvers,
                    "encoded_string":encoded_string,
                    "image_format":image_format
                }

        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, 'promotionDetails.html', ctx)

class submitPromotion(View, UserObjectMixins):
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            empNo = request.session.__getitem__('Employee_No_')
            docNo = request.POST.get("docNo")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(soap_headers, "FnEmployeePromotionApproval", docNo,
                empNo,
                myAction)
            print(response)
            if response == True:
                messages.success(request, "Request sent successfully")
                return redirect("promotionDetails", pk = docNo)
            messages.error(request, f"{response}")
            return redirect("promotions")
        except Exception as e:
            logging.exception(e)
            return redirect("promotionDetails", pk = docNo)
        
class JobGrade(View, UserObjectMixins):
    async def get(self, request):
        try:
            jobGrade = request.GET.get('jobGrade')
            async with aiohttp.ClientSession() as session:
                task_get_grades = asyncio.ensure_future(self.simple_one_filtered_data(session,
                                                                                      '/QySalaryScale',
                                                                                      'Scale', 'eq', jobGrade))

                response = await asyncio.gather(task_get_grades)
                salary_scale = [x for x in response[0]]
                return JsonResponse(salary_scale, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'success': False,'response':str(e)}, safe=False)
class JobGradePointer(View, UserObjectMixins):
    async def get(self, request):
        try:
            jobGrade = request.GET.get('jobGrade')
            async with aiohttp.ClientSession() as session:
                task_get_grades = asyncio.ensure_future(self.simple_one_filtered_data(session,
                                                                                      '/QySalaryPointers',
                                                                                      'Salary_Scale', 'eq', jobGrade))

                response = await asyncio.gather(task_get_grades)
                salary_scale = [x for x in response[0]]
                return JsonResponse(salary_scale, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'success': False,'response':str(e)}, safe=False)
