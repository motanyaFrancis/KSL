import asyncio
import aiohttp
from django.http import JsonResponse
from django.shortcuts import render, redirect
import requests
from django.conf import settings as config
import json
from django.contrib import messages
import datetime as dt
from django.views import View
from myRequest.views import UserObjectMixins
import base64
import time
import logging
from asgiref.sync import sync_to_async
from django.core.cache import cache

class advance(UserObjectMixins,View):
    def get(self,request):
        starting_time = time.time()
        try:
            fullname =  request.session['full_name']
            empNo =request.session['Employee_No_']
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')

            response = self.one_filter("/QySalaryAdvances","Employee_No","eq",empNo)
            openAdvance = [x for x in response[1] if x['Loan_Status'] == 'Application']
            Pending = [x for x in response[1] if x['Loan_Status'] == 'Being Processed']
            Approved = [x for x in response[1] if x['Loan_Status'] == 'Approved']

            SalaryProducts = config.O_DATA.format("/QyLoanProductTypes")
            SalaryResponse = self.get_object(SalaryProducts)
            salary = SalaryResponse['value']
        except requests.exceptions.RequestException as e:
            logging.exception(e)
            messages.info(request, e)
            return redirect('auth')
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect('auth')
        except Exception as e:
            logging.exception(e)
            messages.error(request,e)
            return redirect('auth')
        total_time = time.time() - starting_time
        ctx = {
            "today": self.todays_date, "res": openAdvance,
            "response": Approved,"time": total_time,
            "pending": Pending,
            "full": fullname,"salary":salary,
            "encoded_string":encoded_string,
            "image_format":image_format
            }
        return render(request,"advance.html",ctx)
    def post(self, request):
        if request.method == "POST":
            try:
                loanNo = request.POST.get('loanNo')
                employeeNo = request.session['Employee_No_'] 
                productType = request.POST.get('productType')
                amountRequested = float(request.POST.get('amountRequested'))
                myUserId = request.session['User_ID']
                installments = int(request.POST.get('installments'))
                myAction = request.POST.get('myAction')

                if installments <=0 or installments > 12:
                    messages.info(request, "Installments cannot be less than 1 or more than 12")
                    return redirect('advance')

                response = self.zeep_client(request).service.FnSalaryAdvanceApplication(
                    loanNo, employeeNo,productType,amountRequested,myUserId,installments, myAction)

                if response != "0" and response != '' and response !=True:
                    messages.success(request, "Success")
                    return redirect('advanceDetail', pk=response) 
                messages.error(request, f'{response}')
                return redirect('advance')
            except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e)
        return redirect('advance')


class Advance_Request(UserObjectMixins,View):
    async def get(self,request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            Advances = []     
                
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(self.simple_one_filtered_data(session,
                                         "/QySalaryAdvances","Employee_No","eq",empNo))

                response = await asyncio.gather(task_get_advances)


                Advances = [x for x in response[0]]         
                
                return JsonResponse(Advances, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({'error': str(e)}, safe=False)
    async def post(self,request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)('soap_headers')
            loanNo = request.POST.get('loanNo')
            employeeNo = await sync_to_async(request.session.__getitem__)('Employee_No_')
            productType = request.POST.get('productType')
            amountRequested = float(request.POST.get('amountRequested'))
            usersId = await sync_to_async(request.session.__getitem__)('User_ID')
            installments = int(request.POST.get('installments'))
            myAction = request.POST.get('myAction')
            
            if installments <=0 or installments > 12:
                    messages.info(request, "Installments cannot be less than 1 or more than 12")
                    return redirect('advance')

            response = self.make_soap_request(soap_headers,'FnSalaryAdvanceApplication',
                                                loanNo, employeeNo,productType,amountRequested,
                                                    usersId,installments, myAction)

            if response !='0' and response != None and response != '':
                return JsonResponse({'response': str(response)}, safe=False)
            return JsonResponse({'error': str(response)}, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'error': str(e)}, safe=False)
class advanceDetail(UserObjectMixins,View):
    def get(self, request,pk):
        try:
            fullname = request.session['User_ID']
            empNo =request.session['Employee_No_']
            encoded_string = cache.get('encoded_string')
            image_format = cache.get('image_format')

            response = self.double_filtered_data("/QySalaryAdvances","Loan_No", "eq",pk,
                            "and","Employee_No","eq",empNo)
            for advance in response[1]:
                res = advance
                state = advance['Loan_Status']

            res_approver = self.one_filter("/QyApprovalEntries","Document_No_","eq",pk)
            Approvers = [x for x in res_approver[1]]

            RejectedResponse = self.one_filter("/QyApprovalCommentLines","Document_No_","eq",pk)
            Comments = [x for x in RejectedResponse[1]]

            res_file = self.one_filter("/QyDocumentAttachments","No_","eq",pk)
            allFiles = [x for x in res_file[1]]

        except requests.exceptions.ConnectionError as e:
            logging.exception(e)
            messages.error(request,e)
            return redirect('advance')
        except KeyError as e:
            messages.info(request, "Session Expired. Please Login")
            logging.exception(e)
            return redirect('auth')
        except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e)
        ctx = {
            "today": self.todays_date, "res": res,
            "Approvers": Approvers, "state": state,"file":allFiles,
            "full": fullname,"Comments":Comments,
            "encoded_string":encoded_string,
            "image_format":image_format
            
            }

        return render(request,"advanceDetails.html",ctx)

class FnRequestSalaryAdvanceApproval(UserObjectMixins,View):
    def post(self,request,pk):
        if request.method == "POST":
            try:
                response = self.zeep_client(request).service.FnRequestSalaryAdvanceApproval(
                    request.session['Employee_No_'],pk)
                print(response)
                if response == True:
                    messages.success(request, "Approval Request Sent Successfully ")
                    return redirect('advanceDetail', pk=pk) 
                messages.error(request, response)
                return redirect('advanceDetail', pk=pk)
            except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e) 
                return redirect('advanceDetail', pk=pk)       
        return redirect('advanceDetail', pk=pk)

class FnCancelSalaryAdvanceApproval(UserObjectMixins,View):
    def post(self,request,pk):
        if request.method == "POST":
            try:
                response = self.zeep_client(request).service.FnCancelSalaryAdvanceApproval(
                    request.session['Employee_No_'],pk)
                if response == True:
                    messages.success(request, "Approval Request Sent Successfully")
                    return redirect('advanceDetail', pk=pk)
                messages.errors(request, response)
                return redirect('advanceDetail', pk=pk) 
            except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e)        
        return redirect('advanceDetail', pk=pk)

class UploadAdvanceAttachment(UserObjectMixins, View):
    def post(self,request,pk):
        if request.method == "POST":
            try:
                tableID = 52177630
                attach = request.FILES.getlist('attachment')
                for files in attach:
                    fileName = request.FILES['attachment'].name
                    attachment = base64.b64encode(files.read())
                    response = config.CLIENT.service.FnUploadAttachedDocument(
                            pk, fileName, attachment, tableID,request.session['User_ID'])
                if response == True:
                    messages.success(request, "File(s) Upload Successful")
                    return redirect('advanceDetail', pk=pk)
                messages.error(request, "Failed, Try Again")
                return redirect('advanceDetail', pk=pk)
            except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e)
        return redirect('advanceDetail', pk=pk)

class DeleteAdvanceAttachment(UserObjectMixins,View):
    def post(self,request,pk):
        if request.method == "POST":
            try:
                docID = int(request.POST.get('docID'))
                tableID= int(request.POST.get('tableID'))
                response = config.CLIENT.service.FnDeleteDocumentAttachment(
                    pk,docID,tableID)

                if response == True:
                    messages.success(request, "Deleted Successfully")
                    return redirect('advanceDetail', pk=pk)
                messages.error(request, response)
                return redirect('advanceDetail', pk=pk)
            except Exception as e:
                messages.error(request,'Failed, 201 denied')
                logging.exception(e)
        return redirect('advanceDetail', pk=pk)

class AdvanceApprovalRequest(UserObjectMixins, View):
    def post(self,request):
        try:
            soap_headers = request.session['soap_headers']
            loanNo = request.POST.get('loanNo')
            soap_function = request.POST.get('soap_function')

            response = self.make_soap_request(soap_headers,soap_function,
                request.session['Employee_No_'], loanNo)
            if response == True:
                return JsonResponse({'success': True, 'message': 'Approval request sent successfully'})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({'success': False, 'error': error})

class CancelAdvanceApproval(UserObjectMixins, View):
    def post(self,request):
        try:
            soap_headers = request.session['soap_headers']
            loanNo = request.POST.get('loanNo')
            soap_function = request.POST.get('soap_function')

            response = self.make_soap_request(soap_headers,soap_function,
                request.session['Employee_No_'], loanNo)
            if response == True:
                return JsonResponse({'success': True, 'message': 'Approval request cancelled'})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({'success': False, 'error': error})
        
class filter_list(UserObjectMixins,View):
    def get(self, request,pk):
        try:
            query = request.GET.get('query')
            empNo =request.session['Employee_No_']
            user_id =request.session['User_ID']
            filter_one = request.GET.get('filter_one')
            filter_two = request.GET.get('filter_two')
            filter_two_type = request.GET.get('filter_two_type')
                        
            
            if filter_two_type == 'user':
                filter_three = user_id
            elif filter_two_type == 'emp':
                filter_three = empNo
    
            response = self.double_filtered_data(query,filter_one, "eq",pk,
                            "and",filter_two,"eq",filter_three)

            for response in response[1]:
                data = response
                return JsonResponse({'success': True, 'data': data}, safe=False)
            return JsonResponse({'success': False, 'error': 'No Loan'})
        except Exception as e:
            logging.exception(e)
            return JsonResponse({'success': False, 'error': e})
