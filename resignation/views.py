import asyncio
import logging
import aiohttp
from django.http import JsonResponse
from django.shortcuts import render,redirect
from myRequest.views import UserObjectMixins
from django.views import View
from asgiref.sync import sync_to_async
from django.contrib import messages
from django.core.cache import cache
# Create your views here.
class Resignation(UserObjectMixins,View):
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            User_ID = await sync_to_async(request.session.__getitem__)('User_ID')
            myAction = request.POST.get('myAction')
            clearanceNo = request.POST.get('clearanceNo')
            print(clearanceNo)
            remarks = request.POST.get('remarks')
            
            response =self.make_soap_request(soap_headers,'FnStaffExitClearance',
                                             myAction,User_ID,empNo,clearanceNo,remarks)
            print(response)
            if response !='0' and response != None and response != '':
                submit = self.make_soap_request(soap_headers,'fnCompleteStaffClearance',User_ID,response)
                print(submit)
                if submit == True:
                    return JsonResponse({'response': "Remarks Added Successfully"}, safe=False)
            return JsonResponse({'error': str(response)}, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'error': str(e)}, safe=False)
        
        
class Clearance(UserObjectMixins,View):
    async def get(self, request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            full_Name = await sync_to_async(request.session.__getitem__)('full_name')
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')
            ctx = {}
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(self.simple_one_filtered_data(session, "/QyHrmExitHeader", "EmployeeNo", "eq", empNo))
                response = await asyncio.gather(task_get_advances)
                new_clearance = [x for x in response[0] if x['Status'] == "New"]
                pending_clearance = [x for x in response[0] if x['Status'] == "Pending Approval"]
                released = [x for x in response[0] if x['Status'] == "Released"]            
                ctx = {
                    "new_clearance" : new_clearance,
                    "pending_clearance": pending_clearance,
                    "released": released,
                    "full": full_Name,
                    "encoded_string":encoded_string,
                    "image_format":image_format
                }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, 'clearance.html', ctx)
    
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            User_ID = await sync_to_async(request.session.__getitem__)('User_ID')
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            exitNo = request.POST.get('exitNo')
            myAction = request.POST.get('myAction')
            natureOfSeparation = request.POST.get('natureOfSeparation')
            reasonForLeaving = request.POST.get('reasonForLeaving')
            satisfactionWithCurrentEmployer = int(request.POST.get('satisfactionWithCurrentEmployer'))
            fairandEqualPolicy = eval(request.POST.get('fairandEqualPolicy'))
            satisfactionWithSupervisor = int(request.POST.get('satisfactionWithSupervisor'))
            relationshipWithSupervisor = request.POST.get('relationshipWithSupervisor')
            workingConditions = int(request.POST.get('workingConditions'))
            workingEnvironment = request.POST.get('workingEnvironment')
            feedbackOnPerformance = request.POST.get('feedbackOnPerformance')
            appraisalSystemWorked = request.POST.get('appraisalSystemWorked')
            whatYouLiked = request.POST.get('whatYouLiked')
            whatYouDisliked = request.POST.get('whatYouDisliked')
            culture_and_feel = request.POST.get('culture_and_feel')
            whatToChange = request.POST.get('whatToChange')
            policesMakingWorkDifficult = eval(request.POST.get('policesMakingWorkDifficult'))
            factorsDetrimentalToRelations = request.POST.get('factorsDetrimentalToRelations')
            suggestionsToImprove = request.POST.get('suggestionsToImprove')
            beneficialConditions = request.POST.get('beneficialConditions')
            organizationalThroughout = request.POST.get('organizationalThroughout')
            describeORganizationManagers = request.POST.get('describeORganizationManagers')
            btwDepartmentsCommunications = request.POST.get('btwDepartmentsCommunications')
            withinDepartmentCommunications = request.POST.get('withinDepartmentCommunications')
            actionToStay = request.POST.get('actionToStay')
            newOfferNotIncurrent = request.POST.get('newOfferNotIncurrent')
            stayIfOffered = eval(request.POST.get('stayIfOffered'))
            recommendToAFriend = int(request.POST.get('recommendToAFriend'))
            explanationForNotRecommending = request.POST.get('explanationForNotRecommending')
            any_otherComment = request.POST.get('any_otherComment')
            
            
            if not explanationForNotRecommending:
                explanationForNotRecommending = ''
                
            if not reasonForLeaving:
                reasonForLeaving = ''
                
            if not factorsDetrimentalToRelations:
                factorsDetrimentalToRelations = ''
                
            if not suggestionsToImprove:
                suggestionsToImprove = ''
                
            if not beneficialConditions:
                beneficialConditions = ''
                
            response = self.make_soap_request(soap_headers,"fnCreateStaffExit",
                                    User_ID,empNo,exitNo,myAction,natureOfSeparation,reasonForLeaving,
                                        satisfactionWithCurrentEmployer,fairandEqualPolicy,satisfactionWithSupervisor,relationshipWithSupervisor,
                                            workingConditions,workingEnvironment,feedbackOnPerformance,appraisalSystemWorked,
                                                whatYouLiked,whatYouDisliked,culture_and_feel,whatToChange,policesMakingWorkDifficult,
                                                    factorsDetrimentalToRelations,suggestionsToImprove,beneficialConditions,
                                                        organizationalThroughout,describeORganizationManagers,
                                                            btwDepartmentsCommunications,withinDepartmentCommunications,
                                                                actionToStay,newOfferNotIncurrent,stayIfOffered,recommendToAFriend,
                                                                    explanationForNotRecommending,any_otherComment)
            if response !='0' and response != None and response != '':
                return JsonResponse({'response': str(response)}, safe=False)
            return JsonResponse({'error': str(response)}, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'error': str(e)}, safe=False)

class ClearanceDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)('full_name')
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')
            async with aiohttp.ClientSession() as session:
                task_get_clearances = asyncio.ensure_future(self.simple_one_filtered_data(session, "/QyHrmExitHeader", "ExitClearanceNo", "eq", pk))
                task_get_approvers = asyncio.ensure_future(self.simple_one_filtered_data(session, "/QyApprovalEntries", "Document_No_", "eq", pk))
            
                response = await asyncio.gather(task_get_clearances,task_get_approvers)
                Approvers = [x for x in response[1]]
                ctx = {
                    "res": response[0][0],
                    "full": full_Name,
                    'Approvers':Approvers,
                    "encoded_string":encoded_string,
                    "image_format":image_format
                }

        except Exception as e:
            logging.exception(e)
            return redirect("clearance")
        return render(request, 'clearanceDetails.html', ctx)
    
class submitClearance(View, UserObjectMixins):
    async def post(self, request,pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            User_ID = await sync_to_async(request.session.__getitem__)('User_ID')

            response = self.make_soap_request(soap_headers, "fnSubmitAndCompleteHRMStaffExit", pk,
                User_ID)
            if response:
                messages.success(request, "submitted successfully")
                return redirect("ClearanceDetails", pk = pk)
            messages.error(request, f"{response}")
            return redirect("ClearanceDetails", pk = pk)
        except Exception as e:
            logging.exception(e)
            return redirect("ClearanceDetails", pk = pk)
        
class QyHrmExitHeader(UserObjectMixins,View):
    async def get(self,request):
        try:
            employeeNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            header = {}
            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(self.simple_one_filtered_data(session,
                                                    "/QyHrmExitHeader","EmployeeNo","eq",employeeNo))

                response = await asyncio.gather(task)
                                
                for x in response[0]:
                    header =x
                
                return JsonResponse(header, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({'error': str(e)}, safe=False)
        
class ClearanceApprovalRequest(UserObjectMixins, View):
    def post(self,request):
        try:
            soap_headers = request.session['soap_headers']
            loanNo = request.POST.get('loanNo')
            soap_function = request.POST.get('soap_function')
            User_ID = request.session['User_ID']
            myAction = request.POST.get('myAction')
            
            print(myAction)

            response = self.make_soap_request(soap_headers,soap_function,loanNo,User_ID,myAction)
            
            if response == True:
                return JsonResponse({'success': True, 'message': 'Request sent successfully'})
            return JsonResponse({'success': False, 'error': response})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({'success': False, 'error': error})